#!/bin/bash

# Defaults
MODE="sample"
USERNAME="shuoxin"

# Parse arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --all)
            MODE="all"
            shift
            ;;
        --sample)
            MODE="sample"
            shift
            ;;
        --username)
            USERNAME="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [--all|--sample] [--username <username>]"
            echo "  --sample:           Pull sample images (default)"
            echo "  --all:              Pull all images"
            echo "  --username <name>:  Docker Hub username (default: shuoxin)"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            echo "Usage: $0 [--all|--sample] [--username <username>]"
            echo "  --sample:           Pull sample images (default)"
            echo "  --all:              Pull all images"
            echo "  --username <name>:  Docker Hub username (default: shuoxin)"
            exit 1
            ;;
    esac
done

# Determine which file to use
if [ "$MODE" = "all" ]; then
    IMAGES_FILE="$(dirname "$0")/dockerhub_images.txt"
    echo "Pulling all images from dockerhub_images.txt..."
else
    IMAGES_FILE="$(dirname "$0")/sample_images.txt"
    echo "Pulling sample images from sample_images.txt..."
fi

echo "Using Docker Hub username: $USERNAME"

# Pull all images, replacing mswebench/ with specified username
# For images that had mswebench/, re-tag them back after pulling
while IFS= read -r original_image || [ -n "$original_image" ]; do
    # Skip empty lines
    if [ -z "$original_image" ]; then
        continue
    fi
    
    # Check if image has mswebench/
    if [[ "$original_image" == mswebench/* ]]; then
        # Replace mswebench/ with USERNAME/
        pull_image="${original_image/mswebench\//${USERNAME}/}"
        echo "Pulling $pull_image..."
        docker pull "$pull_image"
        
        # Re-tag back to original mswebench/ name
        echo "Re-tagging $pull_image -> $original_image"
        docker tag "$pull_image" "$original_image"
    else
        # Pull image as-is (e.g., rynge/einsteintoolkit)
        echo "Pulling $original_image..."
        docker pull "$original_image"
    fi
done < "$IMAGES_FILE"

echo "Done!"
