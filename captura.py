import cv2

# Inicia a captura de vídeo. O número 0 geralmente representa a webcam padrão do computador.
camera = cv2.VideoCapture(0)

# Configurando a resolução exigida no TCC (640 x 480)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

print("Iniciando a câmera... Pressione a tecla 'q' na janela do vídeo para sair.")

# O "while True" cria um loop infinito para capturar quadro a quadro (vídeo)
while True:
    # Lê o frame (quadro) atual da câmera
    sucesso, frame = camera.read()
    
    # Se não conseguiu ler a câmera, ele para o programa
    if not sucesso:
        print("Erro: Não foi possível acessar a câmera.")
        break
        
    # Mostra o frame em uma janela chamada "Triia - Captura de Video"
    cv2.imshow("Triia - Captura de Video", frame)
    
    # Aguarda 1 milissegundo. Se a tecla pressionada for 'q', ele quebra o loop
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Quando sair do loop, libera a câmera e fecha todas as janelas do OpenCV
camera.release()
cv2.destroyAllWindows()