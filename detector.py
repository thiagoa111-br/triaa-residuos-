"""Executa o detector YOLO diretamente em uma janela OpenCV."""

import cv2
from ultralytics import YOLO

def testar_webcam():
    """Testa o modelo treinado sem iniciar o servidor Flask."""

    # Carrega o modelo uma vez antes do loop de captura.
    model = YOLO("best.pt")

    # O indice 0 normalmente representa a webcam principal do computador.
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

        # Ajuste este limiar para equilibrar falsos positivos e falsos negativos.
        results = model.predict(source=frame, conf=0.60, verbose=False)

        # Desenha no frame as caixas e os nomes previstos pelo modelo.
        frame_anotado = results[0].plot()

        # Exibe a imagem anotada em uma janela local.
        cv2.imshow("TRIIA - Identificador de Resíduos", frame_anotado)

        # A tecla q encerra o loop e libera a webcam.
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Libera a câmera e fecha a janela
    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    testar_webcam()