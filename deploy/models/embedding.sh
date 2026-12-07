#!/usr/bin/env bash
#
# Bilim bazasi uchun lokal embedding xizmati — DGX Spark'da.
# BU SKRIPT SPARK'DA ISHLAYDI.
#
#   deploy/models/embedding.sh [model]
#       model: qwen (standart) yoki bge
#
# Nega alohida konteyner: vLLM bitta jarayonda bitta modelni beradi va
# embedding modeli "pooling" rejimida ishlaydi — suhbat modeli bilan bir
# joyda tura olmaydi. 8000-port (Sarob suhbati) tegilmaydi, bu 8002'da.
#
# Nega 127.0.0.1: port tashqariga chiqmaydi. Serverga teskari ssh tunnel
# orqali uzatiladi (spark-tunnels.sh).
#
# GPU CDI orqali beriladi (`--device nvidia.com/gpu=all`), `--runtime nvidia`
# emas: bu mashinada nvidia runtime ro'yxatdan o'tkazilmagan. Tarmoq `host` —
# mavjud vLLM konteynerlari ham shunday ishlaydi.
#
# Xotira: Spark'da 121 GB umumiy, gemma-4-26b 0.35 va qwen3.8-27b 0.28
# ulushni egallagan. 0.06 ulush — taxminan 7 GB, 0.6B modelga ortig'i
# bilan yetadi.
#
set -u

MODEL="${1:-qwen}"
PORT=8002
NAME="sarob-embedding"

case "${MODEL}" in
  qwen)
    MODEL_PATH="/models/qwen3-emb-0.6b"
    SERVED="qwen3-embedding"
    MAXLEN=2048
    EXTRA=""
    ;;
  e5)
    # multilingual-e5-large — XLM-RoBERTa large, 1024 o'lcham, 100+ til.
    # Savol oldiga "query: ", hujjat oldiga "passage: " qo'yish SHART,
    # model shunday o'rgatilgan.
    #
    # 512 — XLM-R ning chegarasi (max_position_embeddings=512), oshirib
    # bo'lmaydi. Bo'laklarimiz o'rtacha 261 belgi, ya'ni joy yetarli.
    MODEL_PATH="/models/e5-large"
    SERVED="e5-large"
    MAXLEN=512
    EXTRA=""
    ;;
  e5i)
    # multilingual-e5-large-instruct — e5-large bilan bir xil tuzilma,
    # lekin ko'rsatmali savollarga moslab o'rgatilgan. Savol oldiga
    # "Instruct: ...\nQuery: ", hujjat oldiga esa HECH NARSA qo'yilmaydi.
    MODEL_PATH="/models/e5-instruct"
    SERVED="e5-instruct"
    MAXLEN=512
    EXTRA=""
    ;;
  qwen4b)
    # Qwen3-Embedding-4B — 2560 o'lcham. 0.6B dan farqli o'laroq lotin
    # va kirill yozuvini bir ma'noga keltira olishi kutilyapti.
    MODEL_PATH="/models/qwen3-emb-4b"
    SERVED="qwen3-emb-4b"
    MAXLEN=2048
    EXTRA=""
    ;;
  bge)
    # bge-m3 omborida safetensors yo'q — og'irliklar pytorch_model.bin ichida,
    # va vLLM 0.31 uni BertModel sifatida yuklay olmadi ("no module or
    # parameter named 'weight'"). Shuning uchun ishlatilmayapti.
    MAXLEN=2048
    MODEL_PATH="/models/bge-m3"
    SERVED="bge-m3"
    EXTRA="--load-format pt"
    ;;
  *)
    echo "Noma'lum model: ${MODEL} (qwen, qwen4b, e5, e5i yoki bge)" >&2
    exit 1
    ;;
esac

docker rm -f "${NAME}" >/dev/null 2>&1 || true

docker run -d --name "${NAME}" \
  --restart unless-stopped \
  --device nvidia.com/gpu=all \
  --ipc host \
  --network host \
  -v "${SAROB_MODELS:-$HOME/models}:/models:ro" \
  -v "$HOME/.cache/vllm:/root/.cache/vllm" \
  vllm/vllm-openai:v0.31.0 \
  --model "${MODEL_PATH}" \
  --served-model-name "${SERVED}" \
  --runner pooling \
  --host 127.0.0.1 \
  --port ${PORT} \
  --max-model-len ${MAXLEN} \
  --gpu-memory-utilization ${GPU_ULUSH:-0.06} \
  --max-num-seqs 64 \
  ${EXTRA}

echo "${NAME} ko'tarilmoqda (${SERVED}, port ${PORT})"
echo "Tekshirish:  curl -s http://127.0.0.1:${PORT}/v1/models"
echo "Jurnal:      docker logs -f ${NAME}"
