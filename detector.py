import cv2
from ultralytics import YOLO

def testar_webcam():
    # 1. Carrega o modelo que você acabou de treinar
    model = YOLO("best.pt")

    # 2. Inicia a webcam (0 costuma ser a webcam integrada do notebook)
    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Erro: Não foi possível abrir a webcam.")
        return

    print("--- DETECTOR TRIIA INICIADO ---")
    print("Aperte a tecla 'q' na janela da câmera para encerrar.")

    while True:
        success, frame = cap.read()
        if not success:
            print("Não foi possível ler a imagem da câmera.")
            break

        # 3. Processa a imagem na IA (exige pelo menos 50% de confiança para mostrar)
        results = model.predict(source=frame, conf=0.5, verbose=False)

        # 4. Desenha as caixas e rótulos no vídeo
        frame_anotado = results[0].plot()

        # 5. Mostra o resultado na tela
        cv2.imshow("TRIIA - Identificador de Resíduos", frame_anotado)

        # Se pressionar a tecla 'q', fecha a janela
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Libera a câmera e fecha a janela
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    testar_webcam()