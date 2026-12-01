# GeneWeaver

Python project for DNA guide and target sequence processing.

## Requirements
- Python 3.10 or later
- pip

## Setup (Windows PowerShell)

1. Create virtual environment:
   `py -m venv .venv`

2. Activate:
   `.\.venv\Scripts\Activate.ps1`

3. Install dependencies:
   `pip install -r requirements.txt`

4. Run application:
   `python app.py`

5. Deactivate:
   `deactivate`

Expected output: `Welcome to GeneWeaver!`

See GPU_ENVIRONMENT.md for hardware and acceleration details.

## GPU Support

GPU acceleration is optional. GeneWeaver supports CPU execution
without requiring dedicated GPU hardware or CUDA libraries.

Check available hardware and acceleration libraries:

`python -m gpu.detect_gpu`

Intel GPU acceleration can be evaluated using PyOpenCL and a
compatible OpenCL runtime. Installing PyOpenCL alone does not
guarantee GPU support.

When no compatible GPU backend is available, GeneWeaver uses
CPU fallback.

See `GPU_ENVIRONMENT.md` for hardware details, optional setup
requirements, and known limitations.
