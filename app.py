"""Servidor web do sistema TRIIA.

Conecta a webcam, o modelo YOLO, o banco SQLite e o dashboard.
"""

from pathlib import Path

from flask import Flask, render_template, Response, jsonify, request
import cv2
from ultralytics import YOLO
import banco
import time
import io
import csv

# Inicializa a aplicacao e garante que a tabela exista antes das requisicoes.
app = Flask(__name__)
banco.init_db()

# O modelo e carregado uma unica vez para evitar recarrega-lo a cada frame.
model = YOLO(str(Path(__file__).resolve().parent / "best.pt"))

# Controla a frequencia de gravacao e o limiar usado na inferencia.
ultimo_registro = 0
confianca_atual = 0.5
ULTIMA_INFERENCIA = 0
INTERVALO_INFERENCIA = 0.15
TAMANHO_INFERENCIA = 320

def gerar_frames():
    """Captura a webcam, classifica o frame e gera frames MJPEG."""
    global ultimo_registro, confianca_atual, ULTIMA_INFERENCIA

    # A camera e aberta quando o endpoint de video e acessado.
    camera = cv2.VideoCapture(0)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    if not camera.isOpened():
        return

    ultimo_resultado = None
    try:
        while True:
            sucesso, frame = camera.read()
            if not sucesso:
                break

            agora = time.time()
            if agora - ULTIMA_INFERENCIA >= INTERVALO_INFERENCIA:
                resultados = model.predict(
                    source=frame,
                    conf=confianca_atual,
                    imgsz=TAMANHO_INFERENCIA,
                    max_det=10,
                    verbose=False,
                )
                ultimo_resultado = resultados[0]
                ULTIMA_INFERENCIA = agora

            if ultimo_resultado is not None:
                frame_anotado = ultimo_resultado.plot(img=frame)
                categoria = None
                confianca = 0.0

                if ultimo_resultado.probs is not None:
                    cls_id = int(ultimo_resultado.probs.top1)
                    categoria = model.names[cls_id]
                    confianca = float(ultimo_resultado.probs.top1conf)
                elif ultimo_resultado.boxes is not None and len(ultimo_resultado.boxes):
                    indice = int(ultimo_resultado.boxes.conf.argmax())
                    cls_id = int(ultimo_resultado.boxes.cls[indice])
                    categoria = model.names[cls_id]
                    confianca = float(ultimo_resultado.boxes.conf[indice])

                if categoria is not None:
                    texto = f"{categoria}: {confianca * 100:.1f}%"
                    cv2.putText(
                        frame_anotado,
                        texto,
                        (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 255, 0),
                        2,
                        cv2.LINE_AA,
                    )

                    if agora - ultimo_registro > 2.0 and confianca >= confianca_atual:
                        banco.registrar_deteccao(categoria, confianca)
                        ultimo_registro = agora

                frame = frame_anotado

            # O navegador recebe cada frame como uma parte do stream MJPEG.
            ret, buffer = cv2.imencode('.jpg', frame)
            if not ret:
                continue
            frame_bytes = buffer.tobytes()

            yield (b'--frame\r\n'
                   b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')
    finally:
        camera.release()

@app.route('/')
def index():
    """Renderiza a pagina principal do dashboard."""
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    """Entrega o stream da webcam para a tag <img> da pagina."""
    return Response(gerar_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/estatisticas')
def estatisticas():
    """Retorna as contagens atuais para atualizacao via JavaScript."""
    dados = banco.obter_estatisticas()
    return jsonify(dados)

@app.route('/api/set_confianca', methods=['POST'])
def set_confianca():
    """Atualiza o limiar recebido do controle do dashboard."""
    global confianca_atual
    dados = request.get_json(silent=True) or {}

    try:
        novo_valor = float(dados['confianca'])
    except (KeyError, TypeError, ValueError):
        return jsonify({"status": "erro", "mensagem": "Informe uma confiança numérica."}), 400

    if not 0.1 <= novo_valor <= 0.9:
        return jsonify({"status": "erro", "mensagem": "A confiança deve estar entre 0.1 e 0.9."}), 400

    confianca_atual = novo_valor
    print(f"Nova confiança configurada para: {confianca_atual * 100:.0f}%")
    return jsonify({"status": "sucesso", "confianca": confianca_atual})

@app.route('/api/exportar_relatorio')
def exportar_relatorio():
    """Converte o historico do banco em um arquivo CSV para download."""
    dados = banco.obter_historico()
    
    si = io.StringIO()
    writer = csv.writer(si, delimiter=';') 
    
    writer.writerow(['ID', 'Categoria', 'Confianca', 'Data e Hora'])
    
    for linha in dados:
        id_reg, categoria, conf, data_hora = linha
        conf_formatada = f"{conf*100:.1f}%" 
        writer.writerow([id_reg, categoria, conf_formatada, data_hora])
        
    output = si.getvalue()
    
    return Response(
        output,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment;filename=relatorio_triia.csv"}
    )

if __name__ == '__main__':
    # Use debug=False em ambiente de producao ou durante a coleta oficial.
    print("Iniciando o Dashboard Triia na porta 5000...")
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)