# Importa o Flask e ferramentas para responder às requisições do navegador
from flask import Flask, render_template, Response, jsonify
# Importa o OpenCV (visão computacional) e o YOLOv11 (Inteligência Artificial)
import cv2
from ultralytics import YOLO
# Importa o arquivo banco.py que nós criamos no passo 1
import banco
# Importa a biblioteca de tempo para fazer pausas
import time

# Inicializa o aplicativo web Flask
app = Flask(__name__)

# Chama a função que criamos para garantir que a tabela do banco de dados exista
banco.init_db()

# Carrega a Inteligência Artificial modelo YOLOv11 (versão nano, mais rápida)
model = YOLO("yolo11n.pt")

# Variável que guarda a última vez que salvamos no banco, para não travar o sistema salvando 30 vezes por segundo
ultimo_registro = 0

def gerar_frames():
    """Função que captura a câmera, passa pela IA e envia a imagem para o site."""
    global ultimo_registro
    
    # Abre a câmera e define a resolução (640x480) conforme o TCC
    camera = cv2.VideoCapture(0)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    # Loop contínuo de captura (igual fizemos no arquivo captura.py)
    while True:
        sucesso, frame = camera.read()
        if not sucesso:
            break
        
        # Passa a imagem atual da câmera pela IA do YOLOv11
        resultados = model(frame, stream=True)
        
        # Pega a hora exata deste momento
        agora = time.time()
        
        for r in resultados:
            # Verifica se já se passaram mais de 2 segundos desde a última gravação no banco
            if agora - ultimo_registro > 2.0:
                # O 'r.boxes' contém tudo que a IA encontrou na tela
                for box in r.boxes:
                    cls_id = int(box.cls[0])           # Pega o ID da categoria
                    nome_classe = model.names[cls_id]  # Converte o ID no nome em texto (ex: 'bottle')
                    confianca = float(box.conf[0])     # Pega o nível de certeza
                    
                    # Só grava no banco se a IA tiver mais de 50% (0.5) de certeza do que está vendo
                    if confianca > 0.5: 
                        banco.registrar_deteccao(nome_classe, confianca) # Chama a função do banco.py
                        ultimo_registro = agora # Atualiza o relógio

            # Desenha as caixas coloridas e nomes em cima do quadro (frame) da câmera
            frame = r.plot()

        # Converte a imagem para o formato JPEG (que a web entende)
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        # Despacha essa imagem de volta para o navegador do usuário
        # Esse formato (yield e partes) é usado para transmitir vídeos contínuos (streaming) via HTTP
        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')


# === DEFINIÇÃO DAS ROTAS (PÁGINAS DO SISTEMA) ===

# Rota principal ('/'): Quando o usuário acessa http://localhost:5000/
@app.route('/')
def index():
    # Ele devolve a tela (HTML) que está na pasta templates
    return render_template('index.html')


# Rota do vídeo ('/video_feed'): O HTML chama essa rota usando a tag <img src="/video_feed">
@app.route('/video_feed')
def video_feed():
    # Ele responde enviando o fluxo de imagens gerado pela função 'gerar_frames'
    return Response(gerar_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')


# Rota das estatísticas ('/api/estatisticas'): O JavaScript chama essa rota a cada 2 segundos
@app.route('/api/estatisticas')
def estatisticas():
    # Ele pede os dados pro banco.py...
    dados = banco.obter_estatisticas()
    # ...e devolve pro JavaScript em formato JSON
    return jsonify(dados)


# Se alguém rodar 'python app.py' no terminal, essa linha liga o servidor
if __name__ == '__main__':
    print("Iniciando o Dashboard Triia na porta 5000...")
    # debug=True faz com que o servidor reinicie sozinho se você salvar alguma alteração no código!
    app.run(host='0.0.0.0', port=5000, debug=True)