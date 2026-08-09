import cv2
from ultralytics import YOLO

# 1. Carrega o modelo YOLOv11 (versão nano)
model = YOLO("yolo11n.pt")

# 2. Inicia a webcam
camera = cv2.VideoCapture(0)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

print("Iniciando a IA YOLOv11... Pressione 'q' na janela para sair.")

while True:
    sucesso, frame = camera.read()
    
    if not sucesso:
        print("Erro ao ler a câmera.")
        break

    # 3. Executa o YOLOv11 no quadro da câmera
    resultados = model(frame, stream=True)

    # 4. Desenha os retângulos e nomes dos objetos reconhecidos
    for resultado in resultados:
        frame_desenhado = resultado.plot()

    # 5. Exibe a janela com o resultado da IA
    cv2.imshow("Triia - Detector de Residuos (YOLOv11)", frame_desenhado)

    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

camera.release()
cv2.destroyAllWindows()