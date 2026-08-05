import numpy as np
import rasterio
import os
import config

def load_geotiff(filepath, default_size=config.MAP_SIZE):
    if os.path.exists(filepath):
        with rasterio.open(filepath) as dataset:
            # Leer la primera banda y asegurar formato flotante
            data = dataset.read(1).astype(np.float32)
            return data
    else:
        print(f"Advertencia: {filepath} no encontrado. Generando datos sintéticos de Puno.")
        return _generate_synthetic_puno(default_size)

def load_terrain_data(filepath):
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"No se encontró {filepath}.")
    data = np.load(filepath)
    
    vertices = np.ascontiguousarray(data['vertices'], dtype=np.float32)
    normals = np.ascontiguousarray(data['normals'], dtype=np.float32)
    uvs = np.ascontiguousarray(data['uvs'], dtype=np.float32)
    indices = np.ascontiguousarray(data['indices'], dtype=np.uint32)
    alturas = data['alturas_crudas']
    
    # NUEVO: Cargamos la máscara
    mask = np.ascontiguousarray(data['mask'], dtype=np.float32)
    
    return vertices, normals, uvs, indices, alturas, mask

def _generate_synthetic_puno(size):
    # Genera una matriz que simula el altiplano (altitud media ~3800m)
    # y el lago Titicaca a la derecha
    x = np.linspace(0, 10, size)
    y = np.linspace(0, 10, size)
    X, Y = np.meshgrid(x, y)
    
    # Ecuación simple para simular relieve: altiplano + algunas montañas
    base_altitude = 3812.0 # Nivel del Titicaca
    noise = np.sin(X) * np.cos(Y) * 500
    dem = base_altitude + noise + 100
    
    # Hundir la zona este simulando el lago Titicaca
    dem[:, int(size*0.6):] = base_altitude 
    return dem.astype(np.float32)