#!/bin/bash

set -e  # Exit on errors

TIMESTAMP=$(date +"%Y-%m-%d %H:%M:%S")
COMMIT_MESSAGE="update: $TIMESTAMP"

# ------------------------------------------------------------
# ABSOLUTE WORKSPACE ROOT
# ------------------------------------------------------------
WORKSPACE_DIR="/home/mfsli1/karrie"

echo "🎯 Forcing execution context to absolute workspace root: $WORKSPACE_DIR"
cd "$WORKSPACE_DIR"

# ----------------------------
# ENSURE REPO EXISTS LOCALLY
# ----------------------------
if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "Initializing new Git repository..."
  git init
fi

# ----------------------------
# DETECT BRANCH
# ----------------------------
CURRENT_BRANCH=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "main")

if [ "$CURRENT_BRANCH" = "HEAD" ] || [ "$CURRENT_BRANCH" = "master" ]; then
  CURRENT_BRANCH="main"
  git checkout -b "$CURRENT_BRANCH" 2>/dev/null || git branch -m "$CURRENT_BRANCH"
fi

# ----------------------------
# STAGE & COMMIT FIRST (Fixes the gh empty repo bug)
# ----------------------------
echo "Staging changes inside $WORKSPACE_DIR..."
git add .

if git diff --cached --quiet; then
  echo "No changes to commit."
else
  echo "Committing: $COMMIT_MESSAGE"
  git commit -m "$COMMIT_MESSAGE"
fi

# ----------------------------
# CHECK/SET REMOTE
# ----------------------------
REMOTE_URL=$(git remote get-url origin 2>/dev/null || echo "")

if [ -z "$REMOTE_URL" ]; then
  echo "No remote found. Creating GitHub repo automatically..."

  # Safely extracts project directory name ("karrie")
  REPO_NAME=$(basename "$WORKSPACE_DIR")

  # Create repo on GitHub using gh CLI (now works because a commit exists!)
  gh repo create "$REPO_NAME" --source=. --public --push

  echo "✅ Remote created and initial push done!"
  exit 0
fi

# ----------------------------
# PUSH CHANGES (For normal subsequent runs)
# ----------------------------
UPSTREAM=$(git rev-parse --abbrev-ref --symbolic-full-name @{u} 2>/dev/null)

if [ -z "$UPSTREAM" ]; then
  echo "Setting upstream to origin/$CURRENT_BRANCH"
  git push --set-upstream origin "$CURRENT_BRANCH"
else
  echo "Pushing to $UPSTREAM"
  git push
fi

echo "✅ Done!"