#!/usr/bin/env bash
# Preparar variáveis de ambiente recomendadas para evitar problemas com OpenBLAS / Tensor imports
# Uso: source scripts/prepare_env.sh

# reduzir número de threads de BLAS/OMP para evitar erro pthread_create
export OPENBLAS_NUM_THREADS=${OPENBLAS_NUM_THREADS:-1}
export OMP_NUM_THREADS=${OMP_NUM_THREADS:-1}
export MKL_NUM_THREADS=${MKL_NUM_THREADS:-1}

# Preferir isolar operações pesadas em subprocessos
export MUSIC_ANALYZER_ISOLATE_HEAVY=${MUSIC_ANALYZER_ISOLATE_HEAVY:-1}

# Limite de memória por tarefa em MB (opcional)
# export MUSIC_ANALYZER_PER_TASK_MEM_MB=2048

# Forçar modo eco em arquivos grandes (opcional)
# export MUSIC_ANALYZER_FORCE_ECO=1

echo "Ambiente preparado: OPENBLAS_NUM_THREADS=$OPENBLAS_NUM_THREADS OMP_NUM_THREADS=$OMP_NUM_THREADS MUSIC_ANALYZER_ISOLATE_HEAVY=$MUSIC_ANALYZER_ISOLATE_HEAVY"
