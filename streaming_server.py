from flask import Flask, render_template_string, request, send_file, jsonify, Response
import os
from pathlib import Path
import mimetypes

app = Flask(__name__)

# Configuración
VIDEO_FOLDER = os.getenv('VIDEO_FOLDER', 'videos')
ALLOWED_EXTENSIONS = {'.mp4', '.avi', '.mkv', '.mov', '.webm', '.flv', '.wmv'}

# Crear carpeta de videos si no existe
Path(VIDEO_FOLDER).mkdir(exist_ok=True)

def get_videos():
    """Obtiene lista de videos disponibles"""
    videos = []
    if os.path.exists(VIDEO_FOLDER):
        for file in os.listdir(VIDEO_FOLDER):
            ext = os.path.splitext(file)[1].lower()
            if ext in ALLOWED_EXTENSIONS:
                file_path = os.path.join(VIDEO_FOLDER, file)
                file_size = os.path.getsize(file_path)
                videos.append({
                    'name': os.path.splitext(file)[0],
                    'filename': file,
                    'path': f'/video/{file}',
                    'size': f"{file_size / (1024*1024):.2f} MB"
                })
    return sorted(videos, key=lambda x: x['name'])

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mi Streaming Local</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            padding: 20px;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
        }
        
        header {
            text-align: center;
            color: white;
            margin-bottom: 40px;
        }
        
        h1 {
            font-size: 3em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        
        .subtitle {
            font-size: 1.2em;
            opacity: 0.9;
        }
        
        .stats {
            margin-top: 15px;
            font-size: 1em;
            opacity: 0.8;
        }
        
        .video-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
            gap: 30px;
            margin-top: 40px;
        }
        
        .video-card {
            background: white;
            border-radius: 15px;
            overflow: hidden;
            box-shadow: 0 10px 30px rgba(0,0,0,0.3);
            transition: transform 0.3s ease, box-shadow 0.3s ease;
            cursor: pointer;
        }
        
        .video-card:hover {
            transform: translateY(-10px);
            box-shadow: 0 15px 40px rgba(0,0,0,0.4);
        }
        
        .video-thumbnail {
            width: 100%;
            height: 200px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 4em;
            color: white;
        }
        
        .video-info {
            padding: 20px;
        }
        
        .video-title {
            font-size: 1.3em;
            font-weight: bold;
            color: #333;
            margin-bottom: 5px;
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
        }
        
        .video-size {
            font-size: 0.9em;
            color: #666;
            margin-bottom: 15px;
        }
        
        .play-button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 25px;
            cursor: pointer;
            font-size: 1em;
            font-weight: bold;
            width: 100%;
            transition: opacity 0.3s ease;
        }
        
        .play-button:hover {
            opacity: 0.9;
        }
        
        .modal {
            display: none;
            position: fixed;
            top: 0;
            left: 0;
            width: 100%;
            height: 100%;
            background: rgba(0,0,0,0.95);
            z-index: 1000;
            align-items: center;
            justify-content: center;
        }
        
        .modal.active {
            display: flex;
        }
        
        .modal-content {
            width: 90%;
            max-width: 1200px;
            position: relative;
        }
        
        .close-button {
            position: absolute;
            top: -40px;
            right: 0;
            background: white;
            border: none;
            width: 40px;
            height: 40px;
            border-radius: 50%;
            font-size: 1.5em;
            cursor: pointer;
            color: #333;
            transition: background 0.3s ease;
        }
        
        .close-button:hover {
            background: #f0f0f0;
        }
        
        video {
            width: 100%;
            border-radius: 10px;
            box-shadow: 0 10px 50px rgba(0,0,0,0.5);
        }
        
        .empty-state {
            text-align: center;
            color: white;
            padding: 60px 20px;
        }
        
        .empty-state h2 {
            font-size: 2em;
            margin-bottom: 20px;
        }
        
        .empty-state p {
            font-size: 1.2em;
            opacity: 0.8;
            max-width: 600px;
            margin: 0 auto;
            line-height: 1.6;
        }
        
        .loading {
            text-align: center;
            color: white;
            padding: 40px;
            font-size: 1.5em;
        }
        
        @media (max-width: 768px) {
            h1 {
                font-size: 2em;
            }
            
            .video-grid {
                grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
                gap: 20px;
            }
            
            .modal-content {
                width: 95%;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🎬 Mis videos </h1>
            <p class="subtitle">Tu plataforma personal de video</p>
            <div class="stats" id="stats">Cargando...</div>
        </header>
        
        <div class="loading" id="loading">⏳ Cargando videos...</div>
        <div id="videoGrid" class="video-grid" style="display: none;"></div>
        
        <div class="empty-state" id="emptyState" style="display: none;">
            <h2>📁 No hay videos disponibles</h2>
            <p>Agrega archivos de video (MP4, AVI, MKV, MOV, WebM, FLV, WMV) a la carpeta "videos" para comenzar a disfrutar de tu contenido.</p>
            <p style="margin-top: 20px; font-size: 1em;">💡 Los videos aparecerán automáticamente al recargar la página.</p>
        </div>
    </div>
    
    <div class="modal" id="videoModal">
        <div class="modal-content">
            <button class="close-button" onclick="closeVideo()" title="Cerrar (ESC)">✕</button>
            <video id="videoPlayer" controls autoplay>
                Tu navegador no soporta el elemento de video.
            </video>
        </div>
    </div>
    
    <script>
        let videos = [];
        
        async function loadVideos() {
            try {
                const response = await fetch('/api/videos');
                if (!response.ok) throw new Error('Error al cargar videos');
                videos = await response.json();
                renderVideos();
                updateStats();
            } catch (error) {
                console.error('Error:', error);
                document.getElementById('loading').textContent = '❌ Error al cargar videos';
            }
        }
        
        function updateStats() {
            const stats = document.getElementById('stats');
            const loading = document.getElementById('loading');
            loading.style.display = 'none';
            stats.textContent = `📊 ${videos.length} video${videos.length !== 1 ? 's' : ''} disponible${videos.length !== 1 ? 's' : ''}`;
        }
        
        function renderVideos() {
            const grid = document.getElementById('videoGrid');
            const emptyState = document.getElementById('emptyState');
            
            if (videos.length === 0) {
                grid.style.display = 'none';
                emptyState.style.display = 'block';
                return;
            }
            
            grid.style.display = 'grid';
            emptyState.style.display = 'none';
            
            grid.innerHTML = videos.map((video, index) => `
                <div class="video-card" onclick="playVideo('${video.path}', '${video.name}')">
                    <div class="video-thumbnail">
                        ▶️
                    </div>
                    <div class="video-info">
                        <div class="video-title" title="${video.name}">${video.name}</div>
                        <div class="video-size">${video.size}</div>
                        <button class="play-button">Reproducir</button>
                    </div>
                </div>
            `).join('');
        }
        
        function playVideo(path, name) {
            const modal = document.getElementById('videoModal');
            const player = document.getElementById('videoPlayer');
            player.src = path;
            modal.classList.add('active');
            document.title = `▶️ ${name} - Mi Streaming`;
        }
        
        function closeVideo() {
            const modal = document.getElementById('videoModal');
            const player = document.getElementById('videoPlayer');
            player.pause();
            player.src = '';
            modal.classList.remove('active');
            document.title = 'Mi Streaming Local';
        }
        
        // Cerrar con click fuera del video
        document.getElementById('videoModal').addEventListener('click', function(e) {
            if (e.target === this) {
                closeVideo();
            }
        });
        
        // Cerrar con tecla Escape
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                closeVideo();
            }
        });
        
        // Cargar videos al iniciar
        loadVideos();
        
        // Recargar videos cada 30 segundos
        setInterval(loadVideos, 30000);
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    """Página principal"""
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/videos')
def api_videos():
    """API para obtener lista de videos"""
    return jsonify(get_videos())

@app.route('/video/<filename>')
def stream_video(filename):
    """Endpoint para streaming de video con soporte de range requests"""
    video_path = os.path.join(VIDEO_FOLDER, filename)
    
    if not os.path.exists(video_path):
        return jsonify({'error': 'Video no encontrado'}), 404
    
    # Soporte para streaming parcial (range requests)
    range_header = request.headers.get('Range', None)
    if not range_header:
        return send_file(video_path)
    
    size = os.path.getsize(video_path)
    byte1, byte2 = 0, None
    
    m = range_header.replace('bytes=', '').split('-')
    byte1 = int(m[0])
    if m[1]:
        byte2 = int(m[1])
    
    length = size - byte1
    if byte2 is not None:
        length = byte2 - byte1 + 1
    
    data = None
    with open(video_path, 'rb') as f:
        f.seek(byte1)
        data = f.read(length)
    
    rv = Response(data, 206, mimetype=mimetypes.guess_type(video_path)[0], direct_passthrough=True)
    rv.headers.add('Content-Range', f'bytes {byte1}-{byte1 + length - 1}/{size}')
    rv.headers.add('Accept-Ranges', 'bytes')
    return rv

@app.route('/health')
def health():
    """Health check endpoint"""
    videos_count = len(get_videos())
    return jsonify({
        'status': 'ok',
        'videos': videos_count,
        'video_folder': VIDEO_FOLDER
    })

if __name__ == '__main__':
    print("\n" + "="*60)
    print("🎬 SERVIDOR DE STREAMING INICIADO")
    print("="*60)
    print(f"\n📁 Carpeta de videos: {os.path.abspath(VIDEO_FOLDER)}")
    print(f"📊 Videos disponibles: {len(get_videos())}")
    print(f"\n🌐 Acceso local: http://localhost:5000")
    print(f"📱 Acceso en red: http://[TU_IP]:5000")
    print(f"💚 Health check: http://localhost:5000/health")
    print("\n💡 Agrega videos a la carpeta 'videos' y recarga la página")
    print("🛑 Presiona Ctrl+C para detener el servidor\n")
    print("="*60 + "\n")
    
    # Usar gunicorn en producción si está disponible
    try:
        from gunicorn.app.base import BaseApplication
        
        class StandaloneApplication(BaseApplication):
            def __init__(self, app, options=None):
                self.options = options or {}
                self.application = app
                super().__init__()
            
            def load_config(self):
                for key, value in self.options.items():
                    self.cfg.set(key.lower(), value)
            
            def load(self):
                return self.application
        
        options = {
            'bind': '0.0.0.0:5000',
            'workers': 4,
            'worker_class': 'sync',
            'timeout': 120,
        }
        StandaloneApplication(app, options).run()
    except ImportError:
        # Fallback a Flask development server
        app.run(host='0.0.0.0', port=5000, debug=False)