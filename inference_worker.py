"""Worker local de câmera/YOLO. Node.js recebe eventos JSON pela saída padrão."""
import base64
import json
import os
from pathlib import Path
import unicodedata
import sys
import threading
import time

# Reserva stdout para o protocolo; logs das bibliotecas seguem para stderr.
protocol = sys.stdout
sys.stdout = sys.stderr

import cv2
from ultralytics import YOLO

stop = threading.Event()
confidence = 0.5


def category_key(name):
    normalized = ''.join(c for c in unicodedata.normalize('NFKD', str(name).replace('\ufffd', 'a').casefold())
                         if not unicodedata.combining(c)).replace('_', '-').replace(' ', '-')
    return normalized


def canonical_category(name):
    key = category_key(name)
    aliases = {
        'plastic': 'plastico', 'plastico': 'plastico', 'plastic-bottle': 'plastico',
        'plastico-botella': 'plastico',
        'organic': 'organico', 'organico': 'organico', 'food-waste': 'organico',
        'organico-fruta': 'organico',
        'metal': 'metal', 'metal-lata': 'metal',
    }
    return aliases.get(key)


def emit(event):
    protocol.write(json.dumps(event, ensure_ascii=False) + '\n')
    protocol.flush()


def commands():
    global confidence
    for line in sys.stdin:
        try:
            value = json.loads(line).get('confidence')
            if isinstance(value, (int, float)) and not isinstance(value, bool) and 0.1 <= value <= 0.9:
                confidence = value
        except (ValueError, AttributeError):
            pass
    stop.set()


def main():
    threading.Thread(target=commands, daemon=True).start()
    model_path = Path(os.environ.get('MODEL_PATH', str(Path(__file__).resolve().parent / 'best.pt')))
    if not model_path.is_file():
        raise FileNotFoundError(f'Modelo não encontrado: {model_path}')
    model = YOLO(str(model_path))
    class_names = model.names
    supported = {index: canonical_category(name) for index, name in class_names.items()}
    allowed_classes = [index for index, category in supported.items() if category]
    camera = cv2.VideoCapture(int(os.environ.get('CAMERA_INDEX', '0')))
    try:
        if not camera.isOpened():
            raise RuntimeError('Câmera indisponível. Verifique a conexão e feche outros aplicativos que a utilizam.')
        camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        camera.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        while not stop.is_set():
            start = time.monotonic()
            ok, frame = camera.read()
            if not ok:
                raise RuntimeError('Falha ao ler a câmera. Recarregue a página para tentar novamente.')
            threshold = confidence
            result = model.predict(frame, conf=threshold, imgsz=320, max_det=10,
                                   classes=allowed_classes, verbose=False)[0]
            detection = None
            if result.probs is not None:
                idx = int(result.probs.top1)
                score = float(result.probs.top1conf)
                category = supported.get(idx)
                if category:
                    detection = dict(categoria=category, confianca=score)
            elif result.boxes is not None and len(result.boxes):
                idx = int(result.boxes.conf.argmax())
                class_id = int(result.boxes.cls[idx])
                category = supported.get(class_id)
                if category:
                    detection = dict(categoria=category,
                                     confianca=float(result.boxes.conf[idx]))
            if detection and detection['confianca'] < threshold:
                detection = None
            annotated = result.plot()
            ok, jpeg = cv2.imencode('.jpg', annotated, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if ok:
                emit(dict(type='frame', jpeg=base64.b64encode(jpeg).decode('ascii'), detection=detection))
            stop.wait(max(0, 0.15 - (time.monotonic() - start)))
    finally:
        camera.release()


if __name__ == '__main__':
    try:
        main()
    except (BrokenPipeError, KeyboardInterrupt):
        pass
    except Exception as error:
        emit(dict(type='status', status='erro', message=str(error)))
        raise SystemExit(1)
