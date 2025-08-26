#!/bin/bash

# Niue Forecast System - Dual Mode Setup
# This script helps run the forecast system in both Docker and native Python modes

set -e

# Get current user info
USER_ID=$(id -u)
GROUP_ID=$(id -g)
CURRENT_USER=$(id -un)

# Base paths
FORECAST_DIR="/media/judith/10TB1/niuetest/niue-forecast-docker"
TMP_DIR="$FORECAST_DIR/CIS-Pac5-Niue-FC-main/operational_v1/tmp"
CODES_DIR="$FORECAST_DIR/CIS-Pac5-Niue-FC-main/operational_v1/codes"

echo "Niue Forecast System Setup"
echo "=========================="
echo "User: $CURRENT_USER (ID: $USER_ID:$GROUP_ID)"
echo "Forecast Dir: $FORECAST_DIR"
echo ""

# Function to fix permissions
fix_permissions() {
    echo "Fixing permissions for native Python..."
    if [[ $EUID -eq 0 ]]; then
        chown -R $USER_ID:$GROUP_ID "$TMP_DIR"
        echo "✓ Permissions fixed"
    else
        echo "Need sudo to fix permissions:"
        sudo chown -R $USER_ID:$GROUP_ID "$TMP_DIR"
        echo "✓ Permissions fixed"
    fi
}

# Function to build user-compatible Docker image
build_user_docker() {
    echo "Building user-compatible Docker image..."
    cd "$FORECAST_DIR"
    docker build -f Dockerfile.user --build-arg UID=$USER_ID --build-arg GID=$GROUP_ID -t niueforecast-user .
    echo "✓ User-compatible Docker image built: niueforecast-user"
}

# Function to run with Docker (as user)
run_docker_user() {
    echo "Running forecast with Docker (as user $USER_ID:$GROUP_ID)..."
    docker run --user $USER_ID:$GROUP_ID -v /media:/media -ti --rm niueforecast-latest python main_run_operational.py
}

# Function to run with user-built Docker
run_docker_userimage() {
    echo "Running forecast with user-compatible Docker image..."
    docker run -v /media:/media -ti --rm niueforecast-user
}

# Function to run native Python
run_native() {
    echo "Running forecast with native Python..."
    # Activate virtual environment if it exists
    if [ -f "$FORECAST_DIR/venv/bin/activate" ]; then
        source "$FORECAST_DIR/venv/bin/activate"
        echo "✓ Activated Python virtual environment"
    fi
    
    cd "$CODES_DIR"
    python main_run_operational.py
}

# Function to run dry test
run_dry_test() {
    echo "Running system dry test..."
    if [ -f "$FORECAST_DIR/venv/bin/activate" ]; then
        source "$FORECAST_DIR/venv/bin/activate"
    fi
    
    cd "$CODES_DIR"
    python dry_run_test.py
}

# Main menu
case "${1:-menu}" in
    "fix-perms")
        fix_permissions
        ;;
    "build-user-docker")
        build_user_docker
        ;;
    "docker-user")
        run_docker_user
        ;;
    "docker-userimage")
        run_docker_userimage
        ;;
    "native")
        run_native
        ;;
    "dry-test")
        run_dry_test
        ;;
    "menu"|*)
        echo "Available commands:"
        echo "  fix-perms         - Fix permissions for native Python"
        echo "  build-user-docker - Build Docker image that runs as current user"
        echo "  docker-user       - Run existing Docker image as current user"
        echo "  docker-userimage  - Run with user-compatible Docker image"
        echo "  native            - Run with native Python"
        echo "  dry-test          - Run system validation test"
        echo ""
        echo "Examples:"
        echo "  $0 fix-perms"
        echo "  $0 native"
        echo "  $0 docker-user"
        echo "  $0 dry-test"
        ;;
esac
