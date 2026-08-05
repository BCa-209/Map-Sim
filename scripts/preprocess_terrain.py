import numpy as np
import rasterio
from rasterio.features import rasterize # NUEVO IMPORT
from scipy.ndimage import zoom
import os
import json # NUEVO IMPORT

def preprocess_dem(input_tif, geojson_path, output_npz, target_resolution=(512, 512)):
    print(f"Leyendo {input_tif}...")
    
    # 1. Leer DEM con Rasterio
    with rasterio.open(input_tif) as src:
        z_data = src.read(1).astype(np.float32)
        nodata = src.nodata
        if nodata is not None:
            z_data[z_data == nodata] = np.nanmean(z_data[z_data != nodata])
        transform = src.transform
        original_shape = src.shape

    # 1.5. Rasterizar el GeoJSON para crear la máscara de Puno
    print(f"Rasterizando límites desde {geojson_path}...")
    with open(geojson_path, 'r', encoding='utf-8') as f:
        geo_data = json.load(f)
    geometries = [feat['geometry'] for feat in geo_data['features']]
    
    mask_raw = rasterize(
        geometries,
        out_shape=original_shape,
        transform=transform,
        fill=0,             # 0 = Fuera de Puno
        default_value=1,    # 1 = Dentro de Puno
        dtype=np.uint8
    )

    # 2. Reducir Resolución (Downsampling)
    print("Reduciendo resolución...")
    zoom_y = target_resolution[0] / z_data.shape[0]
    zoom_x = target_resolution[1] / z_data.shape[1]
    
    z_data_resized = zoom(z_data, (zoom_y, zoom_x), order=1)
    
    # Reducimos también la máscara (usando order=0 para mantener ceros y unos estrictos)
    mask_resized = zoom(mask_raw, (zoom_y, zoom_x), order=0)
    mask_vertices = mask_resized.flatten().astype(np.float32)

    H, W = z_data_resized.shape

    # 3. Generar Vértices y UVs
    x = np.linspace(-1.0, 1.0, W)
    y = np.linspace(1.0, -1.0, H)
    X, Y = np.meshgrid(x, y)
    
    z_min, z_max = np.min(z_data_resized), np.max(z_data_resized)
    Z = (z_data_resized - z_min) / (z_max - z_min) * 0.5 
    
    vertices = np.stack([X, Y, Z], axis=-1).reshape(-1, 3).astype(np.float32)
    
    u = np.linspace(0.0, 1.0, W)
    v = np.linspace(1.0, 0.0, H)
    U, V = np.meshgrid(u, v)
    uvs = np.stack([U, V], axis=-1).reshape(-1, 2).astype(np.float32)

    # 4. Calcular Normales
    dzdy, dzdx = np.gradient(Z)
    NX = -dzdx * (W / 2.0)
    NY = -dzdy * (H / 2.0)
    NZ = np.ones_like(Z)
    normals = np.stack([NX, NY, NZ], axis=-1)
    norm_length = np.linalg.norm(normals, axis=2, keepdims=True)
    normals = (normals / norm_length).reshape(-1, 3).astype(np.float32)

    # 5. Generar Índices
    x_idx, y_idx = np.meshgrid(np.arange(W - 1), np.arange(H - 1))
    top_left = y_idx * W + x_idx
    top_right = top_left + 1
    bottom_left = (y_idx + 1) * W + x_idx
    bottom_right = bottom_left + 1
    
    t1 = np.stack([top_left, bottom_left, top_right], axis=-1)
    t2 = np.stack([top_right, bottom_left, bottom_right], axis=-1)
    indices = np.concatenate([t1, t2], axis=0).reshape(-1, 3).astype(np.uint32)

    # 6. Guardar todo en .npz (¡Ahora incluyendo la máscara!)
    print(f"Guardando {output_npz}...")
    os.makedirs(os.path.dirname(output_npz), exist_ok=True)
    np.savez_compressed(
        output_npz,
        vertices=vertices,
        normals=normals,
        uvs=uvs,
        indices=indices,
        alturas_crudas=z_data_resized,
        mask=mask_vertices  # NUEVO ARRAY
    )
    print("¡Pre-procesamiento exitoso!")

if __name__ == "__main__":
    INPUT_TIF = "../assets/data/puno_dem_fusion.tif"
    INPUT_GEOJSON = "../assets/data/puno.geojson"  # Asegúrate de tener este archivo
    OUTPUT_FILE = "../assets/data/terrain.npz"
    preprocess_dem(INPUT_TIF, INPUT_GEOJSON, OUTPUT_FILE, target_resolution=(512, 512))