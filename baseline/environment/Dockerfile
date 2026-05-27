FROM node:22-slim

# Install Python and pip
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-pip bash curl \
    && rm -rf /var/lib/apt/lists/*

# Install Playwright and its browser
RUN npm install -g playwright
RUN npx playwright install chromium
RUN npx playwright install-deps chromium

# Install Python dependencies
RUN pip3 install anthropic --break-system-packages

# Install Anthropic CLI for generator calls
RUN npm install -g @anthropic-ai/claude-code

# Create working directories
RUN mkdir -p /workspace/iterations /logs/verifier /evaluator/few_shot_examples

# Copy scripts
COPY scripts/ /scripts/
RUN chmod +x /scripts/*.sh /scripts/*.js /scripts/*.py

# evaluator/ and prompts/ are mounted as volumes at runtime via docker-compose

# Make globally installed node modules resolvable
ENV NODE_PATH=/usr/local/lib/node_modules

WORKDIR /workspace
