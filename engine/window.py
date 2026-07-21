import pygame
from pygame.locals import *
from OpenGL.GL import *
import config

class WindowContext:
    def __init__(self):
        pygame.init()
        # Configurar Pygame para usar OpenGL de doble buffer
        pygame.display.set_mode(
            (config.WINDOW_WIDTH, config.WINDOW_HEIGHT), 
            DOUBLEBUF | OPENGL
        )
        pygame.display.set_caption("Simulador Climático Puno - Motor OpenGL")
        
        # Configuración inicial de OpenGL
        glClearColor(0.0, 0.0, 0.0, 1.0)
        glDisable(GL_DEPTH_TEST) # Simulación 2D, no necesitamos profundidad
        
    def clear(self):
        glClear(GL_COLOR_BUFFER_BIT)
        
    def flip(self):
        pygame.display.flip()
        
    def close(self):
        pygame.quit()