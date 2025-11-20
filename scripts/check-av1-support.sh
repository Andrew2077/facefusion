#!/bin/bash

echo "=========================================="
echo "AV1 Hardware Acceleration Support Check"
echo "=========================================="
echo ""

echo "=== 1. FFmpeg Hardware Acceleration Methods ==="
if command -v ffmpeg &> /dev/null; then
    ffmpeg -hide_banner -hwaccels 2>&1
else
    echo "ERROR: ffmpeg not found in PATH"
fi
echo ""

echo "=== 2. AV1 Decoders Available ==="
if command -v ffmpeg &> /dev/null; then
    echo "Software decoders:"
    ffmpeg -hide_banner -decoders 2>&1 | grep -i "av1" | grep -v "cuvid\|qsv\|videotoolbox\|d3d11va\|vaapi" || echo "  No software AV1 decoders found"
    echo ""
    echo "Hardware decoders:"
    ffmpeg -hide_banner -decoders 2>&1 | grep -i "av1.*cuvid\|av1.*qsv\|av1.*videotoolbox\|av1.*d3d11va\|av1.*vaapi" || echo "  No hardware AV1 decoders found"
else
    echo "ERROR: ffmpeg not found in PATH"
fi
echo ""

echo "=== 3. GPU Information ==="
if command -v nvidia-smi &> /dev/null; then
    echo "NVIDIA GPU detected:"
    nvidia-smi --query-gpu=name,driver_version,compute_cap --format=csv,noheader
    echo ""
    echo "NVDEC (Video Decode) capabilities:"
    nvidia-smi -q 2>/dev/null | grep -A 5 "Video Decoder" || echo "  NVDEC info not available"
else
    echo "NVIDIA GPU: Not detected (nvidia-smi not available)"
fi
echo ""

echo "=== 4. FFmpeg Build Configuration ==="
if command -v ffmpeg &> /dev/null; then
    echo "FFmpeg version and build info:"
    ffmpeg -version 2>&1 | head -1
    echo ""
    echo "AV1-related build flags:"
    ffmpeg -version 2>&1 | grep -i "av1\|dav1d\|aom\|svt\|nvdec\|cuda" || echo "  No AV1-related flags found"
else
    echo "ERROR: ffmpeg not found in PATH"
fi
echo ""

echo "=== 5. Summary ==="
if command -v ffmpeg &> /dev/null; then
    HAS_AV1_SOFTWARE=$(ffmpeg -hide_banner -decoders 2>&1 | grep -i "av1" | grep -v "cuvid\|qsv\|videotoolbox\|d3d11va\|vaapi" | wc -l)
    HAS_AV1_HARDWARE=$(ffmpeg -hide_banner -decoders 2>&1 | grep -i "av1.*cuvid\|av1.*qsv\|av1.*videotoolbox\|av1.*d3d11va\|av1.*vaapi" | wc -l)
    
    if [ "$HAS_AV1_SOFTWARE" -gt 0 ]; then
        echo "✓ Software AV1 decoding: SUPPORTED"
    else
        echo "✗ Software AV1 decoding: NOT SUPPORTED"
    fi
    
    if [ "$HAS_AV1_HARDWARE" -gt 0 ]; then
        echo "✓ Hardware AV1 decoding: SUPPORTED"
    else
        echo "✗ Hardware AV1 decoding: NOT SUPPORTED (will use software fallback)"
    fi
else
    echo "ERROR: Cannot check - ffmpeg not found"
fi

echo ""
echo "=========================================="
echo "Check complete!"
echo "=========================================="

