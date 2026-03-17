#!/bin/bash
# One-command deployment to Google Cloud.
# Prerequisites: gcloud CLI authenticated, Docker running, firebase-tools installed.
# Usage: bash deploy.sh

set -e
REPO_DIR="$(cd "$(dirname "$0")" && pwd)"

# Load .env
if [ -f "$REPO_DIR/.env" ]; then
    set -a; source "$REPO_DIR/.env"; set +a
fi

PROJECT=${GCP_PROJECT:-""}
if [ -z "$PROJECT" ]; then
    echo "ERROR: GCP_PROJECT not set in .env"
    exit 1
fi

REGION=${GCP_REGION:-"us-central1"}
SERVICE_NAME="search-memory"
IMAGE="gcr.io/$PROJECT/$SERVICE_NAME"

echo "=== Search Memory — Deploy to GCP ==="
echo "Project : $PROJECT"
echo "Region  : $REGION"
echo ""

# Enable APIs
echo "▸ Enabling GCP APIs..."
gcloud services enable run.googleapis.com cloudbuild.googleapis.com \
    firestore.googleapis.com --project="$PROJECT" --quiet

# Create Firestore DB (no-op if exists)
echo "▸ Ensuring Firestore database..."
gcloud firestore databases create --location=nam5 --project="$PROJECT" --quiet 2>/dev/null \
    || echo "  (Firestore already exists)"

# Create vector index
echo "▸ Creating Firestore vector index..."
gcloud alpha firestore indexes composite create \
    --collection-group=memories \
    --query-scope=COLLECTION \
    --field-config=vector-config='{"dimension":"768","flat":{}}',field-path=embedding \
    --project="$PROJECT" 2>/dev/null \
    || echo "  (Vector index already exists or is pending)"

# Build + push container
echo "▸ Building container..."
gcloud builds submit --tag="$IMAGE" --project="$PROJECT" "$REPO_DIR"

# Deploy to Cloud Run
echo "▸ Deploying to Cloud Run..."
CLOUD_RUN_URL=$(gcloud run deploy "$SERVICE_NAME" \
    --image="$IMAGE" \
    --platform=managed \
    --region="$REGION" \
    --allow-unauthenticated \
    --set-env-vars="GEMINI_API_KEY=${GEMINI_API_KEY},STORAGE_BACKEND=firestore,GCP_PROJECT=${PROJECT}" \
    --memory=1Gi --cpu=1 \
    --min-instances=0 --max-instances=10 \
    --project="$PROJECT" \
    --format="value(status.url)" \
    --quiet)

echo "  ✓ Cloud Run: $CLOUD_RUN_URL"

# Build + deploy frontend
if [ -f "$REPO_DIR/frontend/.env" ]; then
    echo "▸ Building frontend..."
    # Inject Cloud Run URL
    grep -q "VITE_API_URL" "$REPO_DIR/frontend/.env" \
        && sed -i.bak "s|VITE_API_URL=.*|VITE_API_URL=$CLOUD_RUN_URL|" "$REPO_DIR/frontend/.env" \
        || echo "VITE_API_URL=$CLOUD_RUN_URL" >> "$REPO_DIR/frontend/.env"

    cd "$REPO_DIR/frontend"
    npm install --silent
    npm run build

    # Set up .firebaserc if missing
    if [ ! -f .firebaserc ]; then
        sed "s/your-gcp-project-id/$PROJECT/" .firebaserc.example > .firebaserc
    fi

    echo "▸ Deploying frontend..."
    firebase deploy --only hosting --project="$PROJECT"
else
    echo ""
    echo "⚠  frontend/.env not found — skipping frontend deploy."
    echo "   Copy frontend/.env.example → frontend/.env, fill in Firebase config, then re-run."
fi

echo ""
echo "=== Done ==="
echo "  Backend : $CLOUD_RUN_URL"
echo ""
echo "Next steps:"
echo "  1. Fill in frontend/.env with your Firebase project config"
echo "  2. Re-run: bash deploy.sh"
echo "  3. Add to your local .env:"
echo "       STORAGE_BACKEND=firestore"
echo "       GCP_PROJECT=$PROJECT"
echo "       FIREBASE_UID=<your-uid-from-web-app>"
echo "  4. Restart: bash launch.sh"
