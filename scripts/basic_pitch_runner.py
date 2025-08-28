#!/usr/bin/env python3
"""
Runner simples para Basic Pitch que pode ser invocado via subprocess. Isola o carregamento do TensorFlow em um processo separado.
Uso:
  python scripts/basic_pitch_runner.py --output OUTPUT_DIR input1.wav input2.wav ...
"""
import argparse
import sys
import os
import traceback

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--output', '-o', required=True)
    p.add_argument('--model-path', '-m', default=None)
    p.add_argument('inputs', nargs='+')
    args = p.parse_args()
    try:
        # importar localmente para reduzir startup
        from basic_pitch import ICASSP_2022_MODEL_PATH
        from basic_pitch.inference import predict_and_save
        model_path = args.model_path or str(ICASSP_2022_MODEL_PATH)
        os.makedirs(args.output, exist_ok=True)
        predict_and_save(
            args.inputs,
            args.output,
            save_midi=True,
            sonify_midi=False,
            save_model_outputs=False,
            save_notes=False,
            model_path=model_path,
        )
    except Exception:
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    main()
