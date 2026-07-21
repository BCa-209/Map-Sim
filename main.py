import pygame
from pygame.locals import *
from OpenGL.GL import *
import numpy as np
import math

import config
from engine.window import WindowContext
from engine.shader_loader import load_shaders
from engine.data_texture import DataTexture
from simulation.gis_loader import load_terrain_data
from simulation.thermodynamics import QuadrantPredictor, Thermodynamics
from simulation.json_loader import QuadrantJSONLoader

RUTA_JSON = "assets/data/prediction2.json"  # Ruta al archivo JSON de predicciones
# Función matemática para generar matriz de perspectiva sin librerías extra
def perspective(fov, aspect, near, far):
    f = 1.0 / math.tan(math.radians(fov) / 2.0)
    mat = np.zeros((4, 4), dtype=np.float32)
    mat[0, 0] = f / aspect
    mat[1, 1] = f
    mat[2, 2] = (far + near) / (near - far)
    mat[2, 3] = (2.0 * far * near) / (near - far) # Z-translation
    mat[3, 2] = -1.0 # W-component
    return mat

def build_terrain_mesh(vertices, normals, uvs, indices):
    vao = glGenVertexArrays(1)
    glBindVertexArray(vao)

    # VBO 1: Vértices (Posiciones)
    vbo_pos = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo_pos)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)

    # VBO 2: Normales
    vbo_norm = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo_norm)
    glBufferData(GL_ARRAY_BUFFER, normals.nbytes, normals, GL_STATIC_DRAW)
    glVertexAttribPointer(1, 3, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
    glEnableVertexAttribArray(1)

    # VBO 3: Texturas (UVs)
    vbo_uv = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo_uv)
    glBufferData(GL_ARRAY_BUFFER, uvs.nbytes, uvs, GL_STATIC_DRAW)
    glVertexAttribPointer(2, 2, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
    glEnableVertexAttribArray(2)

    # EBO: Índices
    ebo = glGenBuffers(1)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)

    glBindVertexArray(0)
    return vao, len(indices.flatten())



def build_model_matrix(rot_x, rot_z):
    # Convertir grados a radianes
    rad_x = math.radians(rot_x)
    rad_z = math.radians(rot_z)
    
    # Matriz de rotación en Z (Giro horizontal / Spin)
    cz, sz = math.cos(rad_z), math.sin(rad_z)
    mat_z = np.array([
        [cz, -sz, 0, 0],
        [sz,  cz, 0, 0],
        [ 0,   0, 1, 0],
        [ 0,   0, 0, 1]
    ], dtype=np.float32)
    
    # Matriz de rotación en X (Inclinación / Tilt)
    cx, sx = math.cos(rad_x), math.sin(rad_x)
    mat_x = np.array([
        [1,  0,   0, 0],
        [0, cx, -sx, 0],
        [0, sx,  cx, 0],
        [0,  0,   0, 1]
    ], dtype=np.float32)
    
    # Retornar la combinación de ambas rotaciones
    return mat_x @ mat_z

def main():
    window = WindowContext()
    # ACTIVAMOS PROFUNDIDAD 3D
    glEnable(GL_DEPTH_TEST) 
    
    shader = load_shaders(config.VERT_SHADER_PATH, config.FRAG_SHADER_PATH)
    
    # 1. Cargar Mallas y Datos (Instantáneo)
    vertices, normals, uvs, indices, alturas_crudas = load_terrain_data(config.TERRAIN_PATH)
    
    # 2. Construir la geometría en la GPU
    vao, index_count = build_terrain_mesh(vertices, normals, uvs, indices)
    
    # 3. Iniciar Termodinámica
    thermo_engine = Thermodynamics(alturas_crudas)
    h, w = alturas_crudas.shape    
    predictor = QuadrantJSONLoader(RUTA_JSON)  # Predecimos 100 pasos hacia adelante
    time_index = 0  # Índice de tiempo actual en la línea de tiempo del predictor
    frame_data, time_label = predictor.get_frame(time_index)
    temp_texture = DataTexture(13, 13, frame_data)  # Inicialmente no hay textura de temperatura
    
    # Configurar Matrices de Cámara 3D (Row-Major)
    proj_mat = perspective(45.0, config.WINDOW_WIDTH/config.WINDOW_HEIGHT, 0.1, 100.0)
    
    view_mat = np.eye(4, dtype=np.float32)
    view_mat[1, 3] = -1.0 # Bajar el terreno (para que la cámara quede arriba)
    view_mat[2, 3] = -3.5 # Alejar el terreno 3.5 unidades en el eje Z
    
    # Inclinación inicial del mapa (rotación en X para verlo en perspectiva isométrica)
    model_mat = np.eye(4, dtype=np.float32)
    theta = math.radians(-55.0) # Inclinamos 55 grados
    model_mat[1, 1] = math.cos(theta)
    model_mat[1, 2] = -math.sin(theta)
    model_mat[2, 1] = math.sin(theta)
    model_mat[2, 2] = math.cos(theta)

    # Parámetros iniciales de la cámara
    camera_x = 0.0
    camera_y = -1.0
    camera_z = -3.5
    
    rot_x = -55.0 # Inclinación inicial
    rot_z = 0.0   # Giro inicial

    camera_mode_rotate = False
    # Parámetros de la simulación
    is_paused = False
    
    clock = pygame.time.Clock()
    running = True

    while running:
        dt = clock.tick(config.FPS) / 1000.0
        
        # 1. PROCESAMIENTO DE INPUTS
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            elif event.type == pygame.MOUSEWHEEL:
                camera_z += event.y * 0.2 
                
            elif event.type == pygame.MOUSEMOTION:
                if event.buttons[0]:  # Clic izquierdo presionado
                    if camera_mode_rotate:
                        # Modo Rotación (Altera la matriz Model)
                        rot_z -= event.rel[0] * 0.5  # Gira el mapa
                        rot_x += event.rel[1] * 0.5  # Inclina el mapa
                        
                        # Limitar la inclinación para no poner el mapa boca abajo
                        rot_x = max(-90.0, min(-10.0, rot_x))
                    else:
                        # Modo Paneo (Altera la matriz View)
                        camera_x += event.rel[0] * 0.005
                        camera_y -= event.rel[1] * 0.005
            
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_c:
                    # Activar/Desactivar el Switch
                    camera_mode_rotate = not camera_mode_rotate
                    # Opcional: Centrar la cámara al activar la rotación
                    if camera_mode_rotate:
                        camera_x = 0.0
                        camera_y = -0.5
                        
                elif event.key == pygame.K_SPACE:
                    is_paused = not is_paused
                elif event.key == pygame.K_RIGHT:
                    if time_index < predictor.get_max_index():
                        time_index += 1
                        frame_data, time_label = predictor.get_frame(time_index)
                        temp_texture.update_data(frame_data)
                        print(f"Proyección: {time_label}") # Imprime "+3 horas", "+6 horas", etc.
                    else:
                        print("Fin de la predicción alcanzado.")
                        
                elif event.key == pygame.K_LEFT:
                    if time_index > 0:
                        time_index -= 1
                        frame_data, time_label = predictor.get_frame(time_index)
                        temp_texture.update_data(frame_data)
                        print(f"Proyección: {time_label}")

        # 2. ACTUALIZACIÓN TERMODINÁMICA
        if not is_paused:
            new_temp_data = thermo_engine.update(dt)
            temp_texture.update_data(new_temp_data)
        
        # 3. RECONSTRUCCIÓN DE MATRICES
        view_mat = np.eye(4, dtype=np.float32)
        view_mat[0, 3] = camera_x
        view_mat[1, 3] = camera_y
        view_mat[2, 3] = camera_z
        
        # Llamamos a nuestra nueva función para crear el modelo 3D dinámico
        model_mat = build_model_matrix(rot_x, rot_z)
        
        # 4. RENDERIZADO
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glUseProgram(shader)
        
        glUniformMatrix4fv(glGetUniformLocation(shader, "projection"), 1, GL_TRUE, proj_mat)
        glUniformMatrix4fv(glGetUniformLocation(shader, "view"), 1, GL_TRUE, view_mat)
        glUniformMatrix4fv(glGetUniformLocation(shader, "model"), 1, GL_TRUE, model_mat)
        
        temp_texture.bind(GL_TEXTURE0)
        
        glBindVertexArray(vao)
        glDrawElements(GL_TRIANGLES, index_count, GL_UNSIGNED_INT, None)
        glBindVertexArray(0)
        
        window.flip()

    window.close()

if __name__ == "__main__":
    main()