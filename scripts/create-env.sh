conda init --all
conda create --name ff python=3.12 pip=25.0
conda activate ff
conda install nvidia/label/cuda-12.9.1::cuda-runtime nvidia/label/cudnn-9.10.0::cudnn
conda install -c conda-forge ffmpeg
git clone https://github.com/facefusion/facefusion
cd facefusion
pip install gradio-rangeslider==0.0.8 gradio==5.44.1 numpy>=2.0,<2.3.0 onnx==1.19.1 onnxruntime==1.23.2 opencv-python==4.12.0.88 psutil==7.1.2 tqdm==4.67.1 scipy==1.16.3
python install.py --onnxruntime cuda
conda deactivate
conda activate ff