#!/bin/bash

export PROJECT_ID=voltaic-facet-473615-g4
export LOCATION=us-central1
export TOKEN=$(gcloud auth print-access-token)
export BUCKET="gs://${PROJECT_ID}-vertex-ai-staging"
export GOOGLE_APPLICATION_CREDENTIALS=~/vertex-ai-deployer-key.json
export SA_EMAIL="vertex-ai-agent-deployer@${PROJECT_ID}.iam.gserviceaccount.com"
