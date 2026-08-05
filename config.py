# Ventana y Rendimiento
WINDOW_WIDTH = 1024
WINDOW_HEIGHT = 768
FPS = 60

# Rutas de Archivos
DEM_PATH = "assets/data/puno_dem.tif"
WATER_PATH = "assets/data/puno_water.tif"
TERRAIN_PATH = "assets/data/terrain.npz"  # Cambiado: Ahora usamos el empaquetado NPZ
VERT_SHADER_PATH = "assets/shaders/terrain.vert"
FRAG_SHADER_PATH = "assets/shaders/climate.frag"
# Parámetros del Mapa Base (si no hay TIF)
#MAP_SIZE = 512
MAP_SIZE = 1024