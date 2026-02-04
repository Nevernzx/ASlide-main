#!/bin/bash
# Aslide Environment Setup Script
# Usage: source aslide_env.sh

# Color output for better visibility
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Setting up Aslide environment...${NC}"

# Activate conda environment if needed
if [ -n "$CONDA_PREFIX" ]; then
    echo -e "${YELLOW}Current conda environment: $(basename $CONDA_PREFIX)${NC}"
else
    echo -e "${YELLOW}Activating base conda environment...${NC}"
    source ~/anaconda3/bin/activate
fi

# Set up LD_LIBRARY_PATH for Aslide
ASLIDE_SITE_PACKAGES="$HOME/anaconda3/lib/python3.11/site-packages"

if [ -d "$ASLIDE_SITE_PACKAGES/Aslide" ]; then
    export LD_LIBRARY_PATH="$ASLIDE_SITE_PACKAGES/Aslide/opencv/lib:$LD_LIBRARY_PATH"
    export LD_LIBRARY_PATH="$ASLIDE_SITE_PACKAGES/Aslide/sdpc/lib:$LD_LIBRARY_PATH"
    export LD_LIBRARY_PATH="$ASLIDE_SITE_PACKAGES/Aslide/kfb/lib:$LD_LIBRARY_PATH"
    export LD_LIBRARY_PATH="$ASLIDE_SITE_PACKAGES/Aslide/tron/lib:$LD_LIBRARY_PATH"

    echo -e "${GREEN}✓ Aslide library paths configured${NC}"
    echo -e "${GREEN}✓ Environment ready!${NC}"
    echo ""
    echo "You can now use Aslide in Python:"
    echo "  python -c 'import Aslide; print(Aslide.__version__)'"
else
    echo -e "${YELLOW}Warning: Aslide not found at $ASLIDE_SITE_PACKAGES${NC}"
    echo "Please run: python setup.py install"
fi
