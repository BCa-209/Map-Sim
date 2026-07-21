import json
import numpy as np

class QuadrantJSONLoader:
    def __init__(self, json_filepath):
        self.grid_size = 13
        self.timeline_buffer = []  # Matriz combinada (13, 13, 2)
        self.time_labels = []
        
        self.current_time_index = 0
        self._load_data(json_filepath)

    def _load_data(self, filepath):
        # Estructura esperada del JSON para este ejemplo:
        # {
        #   "predicciones": [
        #       { "paso": 1, "datos": [ {"x": 0, "y": 0, "temp": 12.5, "bool": true}, ... ] },
        #       ...
        #   ]
        # }
        
        with open(filepath, 'r') as f:
            data = json.load(f)
            
        for step_index, step_data in enumerate(data['predicciones']):
            # Matriz de 13x13, con 2 canales por celda (Temperatura, Booleano)
            frame_matrix = np.zeros((self.grid_size, self.grid_size, 2), dtype=np.float32)
            
            for celda in step_data['datos']:
                x = celda['x'] # 0 a 12
                y = celda['y'] # 0 a 12
                
                frame_matrix[y, x, 0] = celda['temp']
                # Convertimos el booleano a 1.0 (True) o 0.0 (False)
                frame_matrix[y, x, 1] = 1.0 if celda['bool'] else 0.0
                
            self.timeline_buffer.append(frame_matrix)
            # Como tu modelo avanza cada 3 horas, guardamos la etiqueta
            self.time_labels.append(f"+{step_index * 3} horas")

    def get_frame(self, index):
        safe_index = max(0, min(index, len(self.timeline_buffer) - 1))
        self.current_time_index = safe_index
        return self.timeline_buffer[safe_index], self.time_labels[safe_index]
    
    def get_max_index(self):
        return len(self.timeline_buffer) - 1