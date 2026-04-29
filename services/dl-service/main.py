import io
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from PIL import Image

from inference import predict
from consul_register import register_with_consul

app = FastAPI(title="Plant Disease DL Service")


@app.on_event("startup")
async def startup():
    register_with_consul()


@app.get("/predict/health")
def health():
    return {"status": "ok", "service": "dl-service"}


@app.post("/predict")
async def predict_disease(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents))
        result = predict(image)
        return JSONResponse(content={
            "disease": result["disease"],
            "confidence": result["confidence"],
            "top_5": result["all_scores"],
        })
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))