#!/bin/bash
# force_cleanup.sh

echo "Forcing cleanup of all arista lab containers..."

# Stop and remove all containers with arista lab prefix
docker ps -a --filter "name=clab-arista" --format "{{.Names}}" | xargs -r docker stop
docker ps -a --filter "name=clab-arista" --format "{{.Names}}" | xargs -r docker rm -f

# Remove any orphaned networks
docker network ls --filter "name=clab" --format "{{.Name}}" | xargs -r docker network rm

# Clean up any dangling volumes
docker volume ls --filter "dangling=true" --format "{{.Name}}" | xargs -r docker volume rm

echo "Docker cleanup complete!"