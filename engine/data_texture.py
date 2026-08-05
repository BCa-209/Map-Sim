from OpenGL.GL import *
import numpy as np

class DataTexture:
    def __init__(self, width, height, data_array):
        self.width = width
        self.height = height
        self.texture_id = glGenTextures(1)
        self.update_data(data_array)
        
        # Configurar filtrado de textura para degradado suave
        glBindTexture(GL_TEXTURE_2D, self.texture_id)
        
        # CAMBIO CLAVE: Usar GL_LINEAR en lugar de GL_NEAREST
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        
        # Opcional pero recomendado: Evitar que los colores se repitan en los bordes del mapa
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        
        glBindTexture(GL_TEXTURE_2D, 0)

    def update_data(self, data_array):
        # Aseguramos que la memoria sea contigua
        data_float32 = np.ascontiguousarray(data_array, dtype=np.float32)
        
        glBindTexture(GL_TEXTURE_2D, self.texture_id)
        # GL_RG32F indica que enviaremos 2 flotantes (Rojo y Verde)
        # GL_RG indica el formato de los datos entrantes
        glTexImage2D(
            GL_TEXTURE_2D, 0, GL_RG32F, 
            self.width, self.height, 0, 
            GL_RG, GL_FLOAT, data_float32
        )
        glBindTexture(GL_TEXTURE_2D, 0)

    def bind(self, texture_unit=GL_TEXTURE0):
        glActiveTexture(texture_unit)
        glBindTexture(GL_TEXTURE_2D, self.texture_id)