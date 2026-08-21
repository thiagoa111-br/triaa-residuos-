"""Servidor web do sistema TRIIA.

Conecta a webcam, o modelo YOLO, o banco SQLite e o dashboard.
"""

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
model = YOLO("best.pt")

# Controla a frequencia de gravacao e o limiar usado na inferencia.
ultimo_registro = 0
confianca_atual = 0.5

def gerar_frames():
    """Captura a webcam, executa a inferencia e gera frames MJPEG."""
    global ultimo_registro, confianca_atual

    # A camera e aberta quando o endpoint de video e acessado.
    camera = cv2.VideoCapture(0)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    while True:
        sucesso, frame = camera.read()
        if not sucesso:
            break
        
        # O mesmo limiar controla as caixas exibidas e os registros salvos.
        resultados = model(frame, stream=True, conf=confianca_atual)
        agora = time.time()
        
        for r in resultados:
            # Evita gravar deteccoes a cada frame do video.
            if agora - ultimo_registro > 2.0:
                for box in r.boxes:
                    cls_id = int(box.cls[0])
                    # Padronizado: Usando 'categoria' para conversar perfeitamente com o banco
                    categoria = model.names[cls_id]
                    confianca = float(box.conf[0])
                    
                    if confianca >= confianca_atual: 
                        banco.registrar_deteccao(categoria, confianca)
                        ultimo_registro = agora

            frame = r.plot()

        # O navegador recebe cada frame como uma parte de um stream MJPEG.
        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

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
    app.run(host='0.0.0.0', port=5000, debug=True)