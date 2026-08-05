import pygame
from OpenGL.GL import *

class UIManager:
    def __init__(self, width, height, model_names):
        self.width = width
        self.height = height
        self.model_names = model_names
        
        pygame.font.init()
        self.font = pygame.font.SysFont('Arial', 18, bold=True)
        self.small_font = pygame.font.SysFont('Arial', 14)
        
        # Estado de la UI
        self.current_model_idx = 0
        self.current_step = 0  # 0 a 16 (0h a 48h)
        
        # Definición geométrica de los botones (X, Y, Ancho, Alto)
        self.btn_rects = []
        for i in range(len(model_names)):
            self.btn_rects.append(pygame.Rect(20, 20 + i * 45, 220, 35))
            
        # Definición geométrica de la Línea de Tiempo
        self.slider_track = pygame.Rect(50, height - 60, width - 100, 10)
        self.is_dragging_slider = False

        # En el __init__:
        self.show_only_puno = False # Estado por defecto
        # Creamos un rectángulo para el botón (debajo de la línea de tiempo, por ejemplo)
        btn_x = self.width - 170
        self.btn_toggle_puno = pygame.Rect(btn_x, 20, 150, 25)
        
        # Textura OpenGL donde inyectaremos la imagen de Pygame
        self.texture_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.texture_id)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glBindTexture(GL_TEXTURE_2D, 0)

    def process_event(self, event):
        """Procesa el clic del ratón y devuelve (Cambió_Modelo, Cambió_Tiempo, Clic_En_UI)"""
        changed_model = False
        changed_time = False
        mouse_on_ui = False
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1: # Clic Izquierdo
            # 1. Comprobar clic en botones de modelos
            for i, rect in enumerate(self.btn_rects):
                if rect.collidepoint(event.pos):
                    self.current_model_idx = i
                    changed_model = True
                    mouse_on_ui = True

            # En la sección de MOUSEBUTTONDOWN:
            if self.btn_toggle_puno.collidepoint(event.pos):
                self.show_only_puno = not self.show_only_puno
                mouse_on_ui = True

            # 2. Comprobar clic en la línea de tiempo (área expandida para facilitar el clic)
            hitbox_slider = self.slider_track.inflate(0, 30)
            if hitbox_slider.collidepoint(event.pos):
                self.is_dragging_slider = True
                mouse_on_ui = True
                
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.is_dragging_slider = False
            
        elif event.type == pygame.MOUSEMOTION:
            # 3. Detectar si el ratón está encima de algún elemento para bloquear la cámara 3D
            if self.slider_track.inflate(0, 30).collidepoint(event.pos):
                mouse_on_ui = True
            for rect in self.btn_rects:
                if rect.collidepoint(event.pos):
                    mouse_on_ui = True
            
            # 4. Arrastrar el slider
            if self.is_dragging_slider:
                mouse_on_ui = True
                # Calcular la posición relativa X en el slider (0.0 a 1.0)
                rel_x = (event.pos[0] - self.slider_track.x) / self.slider_track.width
                rel_x = max(0.0, min(1.0, rel_x)) # Limitar a los bordes
                
                # Convertir a pasos (0 a 16)
                new_step = int(round(rel_x * 16))
                if new_step != self.current_step:
                    self.current_step = new_step
                    changed_time = True

        return changed_model, changed_time, mouse_on_ui

    def render_to_texture(self):
        """Dibuja la UI en Pygame y la pasa a la tarjeta gráfica"""
        # Crear superficie transparente
        surface = pygame.Surface((self.width, self.height), pygame.SRCALPHA)
        
        # 1. Dibujar Botones de Modelos
        for i, rect in enumerate(self.btn_rects):
            color = (50, 150, 255, 200) if i == self.current_model_idx else (40, 40, 40, 180)
            pygame.draw.rect(surface, color, rect, border_radius=5)
            pygame.draw.rect(surface, (200, 200, 200, 255), rect, 2, border_radius=5)
            
            text = self.font.render(self.model_names[i], True, (255, 255, 255))
            surface.blit(text, (rect.x + 10, rect.y + 7))

        # 2. Dibujar Línea de Tiempo
        pygame.draw.rect(surface, (100, 100, 100, 180), self.slider_track, border_radius=5)
        
        # Dibujar progreso
        progress_w = (self.current_step / 16.0) * self.slider_track.width
        prog_rect = pygame.Rect(self.slider_track.x, self.slider_track.y, progress_w, self.slider_track.height)
        pygame.draw.rect(surface, (255, 100, 100, 255), prog_rect, border_radius=5)
        
        # Dibujar el "manubrio" o selector del slider
        handle_x = self.slider_track.x + progress_w
        handle_y = self.slider_track.centery
        pygame.draw.circle(surface, (255, 255, 255), (int(handle_x), int(handle_y)), 10)
        
        # Texto de la línea de tiempo
        time_text = self.font.render(f"Proyección: +{self.current_step * 3} Horas (Paso {self.current_step}/16)", True, (255, 255, 255))
        surface.blit(time_text, (self.slider_track.x, self.slider_track.y - 25))

        # En la sección de dibujar:
        color_btn = (50, 200, 50, 200) if self.show_only_puno else (200, 50, 50, 200)
        pygame.draw.rect(surface, color_btn, self.btn_toggle_puno, border_radius=5)
        text_btn = self.small_font.render("Filtro Puno: ON" if self.show_only_puno else "Filtro Puno: OFF", True, (255, 255, 255))
        surface.blit(text_btn, (self.btn_toggle_puno.x + 10, self.btn_toggle_puno.y + 3))

        # 3. Convertir a textura OpenGL
        # Extraemos los bytes y volteamos el eje Y porque OpenGL lee las imágenes al revés que Pygame
        texture_data = pygame.image.tostring(surface, "RGBA", True)
        
        glBindTexture(GL_TEXTURE_2D, self.texture_id)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, self.width, self.height, 0, GL_RGBA, GL_UNSIGNED_BYTE, texture_data)
        glBindTexture(GL_TEXTURE_2D, 0)
        
        return self.texture_id