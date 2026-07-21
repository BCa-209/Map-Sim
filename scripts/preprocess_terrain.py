import numpy as np
import rasterio
from scipy.ndimage import zoom
import os

def preprocess_dem(input_tif, output_npz, target_resolution=(512, 512)):
    print(f"Leyendo {input_tif}...")
    
    # 1. Leer con Rasterio
    with rasterio.open(input_tif) as src:
        # Leemos la primera banda y reemplazamos los valores "NoData" con la altura media
        z_data = src.read(1).astype(np.float32)
        nodata = src.nodata
        if nodata is not None:
            z_data[z_data == nodata] = np.nanmean(z_data[z_data != nodata])

    # 2. Reducir Resolución (Downsampling)
    print(f"Reduciendo resolución de {z_data.shape} a {target_resolution}...")
    zoom_y = target_resolution[0] / z_data.shape[0]
    zoom_x = target_resolution[1] / z_data.shape[1]
    z_data_resized = zoom(z_data, (zoom_y, zoom_x), order=1) # Interpolación bilineal
    
    H, W = z_data_resized.shape

    # 3. Generar Vértices (X, Y, Z) y Coordenadas de Textura (U, V)
    print("Generando vértices y UVs...")
    # Normalizamos X y Y entre -1.0 y 1.0 para OpenGL
    x = np.linspace(-1.0, 1.0, W)
    y = np.linspace(1.0, -1.0, H) # Y invertido para que el norte quede arriba
    X, Y = np.meshgrid(x, y)
    
    # Escalamos Z para que la altura no sea desproporcionada en la pantalla
    # Puno varía aprox entre 3800m y 5500m. 
    z_min, z_max = np.min(z_data_resized), np.max(z_data_resized)
    Z = (z_data_resized - z_min) / (z_max - z_min) * 0.5 # Factor de exageración vertical
    
    vertices = np.stack([X, Y, Z], axis=-1).reshape(-1, 3).astype(np.float32)
    
    # UVs para mapear luego la textura térmica
    u = np.linspace(0.0, 1.0, W)
    v = np.linspace(1.0, 0.0, H)
    U, V = np.meshgrid(u, v)
    uvs = np.stack([U, V], axis=-1).reshape(-1, 2).astype(np.float32)

    # 4. Calcular Normales (mediante gradiente de altura)
    print("Calculando normales tridimensionales...")
    # El gradiente nos da la pendiente en X y en Y
    dzdy, dzdx = np.gradient(Z)
    
    # El vector normal de una superficie de altura f(x,y) es (-df/dx, -df/dy, 1)
    NX = -dzdx * (W / 2.0) # Ajuste por la escala espacial
    NY = -dzdy * (H / 2.0)
    NZ = np.ones_like(Z)
    
    normals = np.stack([NX, NY, NZ], axis=-1)
    # Normalizamos los vectores a longitud 1
    norm_length = np.linalg.norm(normals, axis=2, keepdims=True)
    normals = (normals / norm_length).reshape(-1, 3).astype(np.float32)

    # 5. Generar Índices para GL_TRIANGLES
    print("Generando malla de índices...")
    # Creamos grillas de índices base
    x_idx, y_idx = np.meshgrid(np.arange(W - 1), np.arange(H - 1))
    
    top_left = y_idx * W + x_idx
    top_right = top_left + 1
    bottom_left = (y_idx + 1) * W + x_idx
    bottom_right = bottom_left + 1
    
    # Triángulo 1 (Arriba-Izquierda, Abajo-Izquierda, Arriba-Derecha)
    t1 = np.stack([top_left, bottom_left, top_right], axis=-1)
    # Triángulo 2 (Arriba-Derecha, Abajo-Izquierda, Abajo-Derecha)
    t2 = np.stack([top_right, bottom_left, bottom_right], axis=-1)
    
    indices = np.concatenate([t1, t2], axis=0).reshape(-1, 3).astype(np.uint32)

    # 6. Guardar en formato .npz (comprimido)
    print(f"Guardando geometría pre-procesada en {output_npz}...")
    os.makedirs(os.path.dirname(output_npz), exist_ok=True)
    
    np.savez_compressed(
        output_npz,
        vertices=vertices,
        normals=normals,
        uvs=uvs,
        indices=indices,
        alturas_crudas=z_data_resized # Guardamos las reales en metros para la lógica climática
    )
    print("¡Pre-procesamiento exitoso!")

if __name__ == "__main__":
    # Ajusta estas rutas según tu estructura de carpetas
    INPUT_FILE = "../assets/data/output_SRTMGL1.tif"  # Tu archivo recién descargado
    OUTPUT_FILE = "../assets/data/terrain.npz"
    
    # Puedes ajustar la resolución si notas que tu tarjeta gráfica aguanta más (ej. 1024x1024)
    preprocess_dem(INPUT_FILE, OUTPUT_FILE, target_resolution=(512, 512))