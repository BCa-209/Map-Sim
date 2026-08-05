import pygame
from pygame import mask
from pygame.locals import *
from OpenGL.GL import *
import numpy as np
import math

import config
from engine.window import WindowContext
from engine.shader_loader import load_shaders
from engine.data_texture import DataTexture
from engine.ui_manager import UIManager   # <- Importamos nuestra nueva UI
from simulation.gis_loader import load_terrain_data
from simulation.json_loader import MultiModelJSONLoader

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

def build_terrain_mesh(vertices, normals, uvs, indices, mask):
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

    # NUEVO: VBO 3 para la Máscara de Puno
    vbo_mask = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, vbo_mask)
    glBufferData(GL_ARRAY_BUFFER, mask.nbytes, mask, GL_STATIC_DRAW)
    glVertexAttribPointer(3, 1, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
    glEnableVertexAttribArray(3)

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

def build_2d_quad():
    """Crea un cuadrado para proyectar la interfaz sobre toda la ventana"""
    vertices = np.array([
        -1.0, -1.0,  0.0, 0.0,
         1.0, -1.0,  1.0, 0.0,
        -1.0,  1.0,  0.0, 1.0,
         1.0,  1.0,  1.0, 1.0,
    ], dtype=np.float32)
    vao = glGenVertexArrays(1)
    vbo = glGenBuffers(1)
    glBindVertexArray(vao)
    glBindBuffer(GL_ARRAY_BUFFER, vbo)
    glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(0))
    glEnableVertexAttribArray(0)
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 16, ctypes.c_void_p(8))
    glEnableVertexAttribArray(1)
    return vao

def main():
    window = WindowContext()
    glEnable(GL_DEPTH_TEST) 
    
    # Cargar los Shaders del terreno 3D y de la UI 2D
    terrain_shader = load_shaders(config.VERT_SHADER_PATH, config.FRAG_SHADER_PATH)
    ui_shader = load_shaders("assets/shaders/ui.vert", "assets/shaders/ui.frag")
    
    # Cargar Geometría
    vertices, normals, uvs, indices, alturas, mask = load_terrain_data(config.TERRAIN_PATH)
    vao_terrain, index_count = build_terrain_mesh(vertices, normals, uvs, indices, mask)
    vao_ui = build_2d_quad()
    
    # Iniciar Modelos JSON
    model_loader = MultiModelJSONLoader()
    model_names = model_loader.get_model_names()
    
    # Iniciar nuestra UI de Pygame
    ui = UIManager(config.WINDOW_WIDTH, config.WINDOW_HEIGHT, model_names)
    
    # Textura térmica inicial
    active_model = model_names[ui.current_model_idx]
    frame_data = model_loader.get_frame(active_model, ui.current_step)
    temp_texture = DataTexture(13, 13, frame_data)
    
    # Parámetros de Cámara
    camera_x, camera_y, camera_z = 0.0, -1.0, -3.5
    rot_x, rot_z = -55.0, 0.0
    camera_mode_rotate = False 
    proj_mat = perspective(45.0, config.WINDOW_WIDTH/config.WINDOW_HEIGHT, 0.1, 100.0)

    clock = pygame.time.Clock()
    running = True

    while running:
        clock.tick(config.FPS)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
                
            # 1. Enviar el evento a la UI primero
            changed_model, changed_time, is_mouse_on_ui = ui.process_event(event)
            
            if changed_model or changed_time:
                # Si tocamos un botón o el slider, actualizamos los colores del mapa 3D
                active_model = model_names[ui.current_model_idx]
                new_data = model_loader.get_frame(active_model, ui.current_step)
                temp_texture.update_data(new_data)
                
            # 2. Si el ratón NO está sobre un elemento de la UI, mover la cámara 3D
            if not is_mouse_on_ui:
                if event.type == pygame.MOUSEWHEEL:
                    camera_z += event.y * 0.2 
                elif event.type == pygame.MOUSEMOTION and event.buttons[0]:
                    if camera_mode_rotate:
                        rot_z -= event.rel[0] * 0.5 
                        rot_x += event.rel[1] * 0.5 
                        rot_x = max(-90.0, min(-10.0, rot_x))
                    else:
                        camera_x += event.rel[0] * 0.005
                        camera_y -= event.rel[1] * 0.005
                        
            # Switch de cámara con 'C'
            if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                camera_mode_rotate = not camera_mode_rotate

        # ==========================================
        # PASO A: RENDERIZAR ESCENA 3D (EL MAPA)
        # ==========================================
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        glEnable(GL_DEPTH_TEST)
        
        glUseProgram(terrain_shader)
        view_mat = np.eye(4, dtype=np.float32)
        view_mat[0, 3], view_mat[1, 3], view_mat[2, 3] = camera_x, camera_y, camera_z
        model_mat = build_model_matrix(rot_x, rot_z)
        
        glUniformMatrix4fv(glGetUniformLocation(terrain_shader, "projection"), 1, GL_TRUE, proj_mat)
        glUniformMatrix4fv(glGetUniformLocation(terrain_shader, "view"), 1, GL_TRUE, view_mat)
        glUniformMatrix4fv(glGetUniformLocation(terrain_shader, "model"), 1, GL_TRUE, model_mat)
        
        # NUEVO: Leer el estado desde la UI (o desde una variable si no usas UI gráfica)
        # y enviarlo al shader
        estado_filtro = 1 if ui.show_only_puno else 0
        glUniform1i(glGetUniformLocation(terrain_shader, "showOnlyPuno"), estado_filtro)
        
        temp_texture.bind(GL_TEXTURE0)
        glBindVertexArray(vao_terrain)
        glDrawElements(GL_TRIANGLES, index_count, GL_UNSIGNED_INT, None)
        
        # ==========================================
        # PASO B: RENDERIZAR LA UI 2D SOBRE EL MAPA
        # ==========================================
        glDisable(GL_DEPTH_TEST) # Desactivamos la profundidad para que se dibuje por encima
        
        # Activar mezcla alfa (para que el fondo de la UI sea transparente)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        
        glUseProgram(ui_shader)
        
        # Obtener textura actualizada desde Pygame
        ui_tex_id = ui.render_to_texture()
        
        glActiveTexture(GL_TEXTURE0)
        glBindTexture(GL_TEXTURE_2D, ui_tex_id)
        glUniform1i(glGetUniformLocation(ui_shader, "uiTex"), 0)
        
        glBindVertexArray(vao_ui)
        glDrawArrays(GL_TRIANGLE_STRIP, 0, 4)
        
        glDisable(GL_BLEND) # Restaurar estado
        glBindVertexArray(0)
        
        window.flip()

    window.close()

if __name__ == "__main__":
    main()