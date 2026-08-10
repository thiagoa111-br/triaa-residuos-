from ultralytics import YOLO

def treinar_modelo():
    # Carrega o modelo base YOLOv11 Nano
    model = YOLO("yolo11n.pt")

    # Inicia o treinamento
    model.train(
        data="dataset/data.yaml",
        epochs=50,
        imgsz=640,
        batch=16,
        device="cpu",                   # Use 'cpu' se não tiver placa de vídeo dedicada da Nvidia
        name="triia_residuos_model"
    )

if __name__ == "__main__":
    treinar_modelo()
    