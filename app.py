from flask import Flask, render_template, Response, jsonify, request
import cv2
from ultralytics import YOLO
import banco
import time
import io
import csv

app = Flask(__name__)
banco.init_db()

# Aqui está a alteração: agora o sistema usa o seu modelo treinado!
model = YOLO("best.pt")

ultimo_registro = 0
confianca_atual = 0.5 

def gerar_frames():
    global ultimo_registro, confianca_atual
    
    camera = cv2.VideoCapture(0)
    camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    while True:
        sucesso, frame = camera.read()
        if not sucesso:
            break
        
        resultados = model(frame, stream=True)
        agora = time.time()
        
        for r in resultados:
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

        ret, buffer = cv2.imencode('.jpg', frame)
        frame_bytes = buffer.tobytes()

        yield (b'--frame\r\n'
               b'Content-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/video_feed')
def video_feed():
    return Response(gerar_frames(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/estatisticas')
def estatisticas():
    dados = banco.obter_estatisticas()
    return jsonify(dados)

@app.route('/api/set_confianca', methods=['POST'])
def set_confianca():
    global confianca_atual
    dados = request.json 
    
    if 'confianca' in dados:
        confianca_atual = float(dados['confianca'])
        print(f"Nova confiança configurada para: {confianca_atual * 100}%")
        return jsonify({"status": "sucesso"})
        
    return jsonify({"status": "erro"}), 400

@app.route('/api/exportar_relatorio')
def exportar_relatorio():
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
    print("Iniciando o Dashboard Triia na porta 5000...")
    app.run(host='0.0.0.0', port=5000, debug=True)