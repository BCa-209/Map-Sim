import numpy as np
import scipy.ndimage

class Thermodynamics:
    def __init__(self, dem_data):
        self.dem_data = dem_data
        self.temperature = 15.0 - ((self.dem_data - 3812.0) / 1000.0) * 6.5
        self.alpha = np.where(self.dem_data <= 3815, 0.05, 0.2).astype(np.float32)
        
        # Historial para la línea de tiempo (Guarda las últimas 500 iteraciones)
        self.history = [self.temperature.copy()]
        self.max_history = 500 
        
    def update(self, dt):
        laplacian = scipy.ndimage.laplace(self.temperature)
        delta_t = self.alpha * laplacian * (dt * 0.1) 
        self.temperature += delta_t
        
        # Simulamos ciclo diurno (Opcional: fuente de calor en el centro)
        center_x, center_y = self.temperature.shape[0]//2, self.temperature.shape[1]//2
        self.temperature[center_x-10:center_x+10, center_y-10:center_y+10] += 0.1
        
        result = self.temperature.astype(np.float32)
        
        # Guardar en la línea de tiempo
        self.history.append(result.copy())
        if len(self.history) > self.max_history:
            self.history.pop(0) # Borrar el más antiguo para no llenar la RAM
            
        return result
        
    def rewind(self):
        # Función para retroceder en el tiempo (tecla Izquierda)
        if len(self.history) > 1:
            self.history.pop() # Eliminamos el estado actual
            self.temperature = self.history[-1].copy() # Volvemos al anterior
        return self.temperature.astype(np.float32)
    
class QuadrantPredictor:
    def __init__(self, steps_to_predict=100):
        self.grid_size = 13
        self.timeline_buffer = []  # Almacena las matrices 13x13
        self.current_time_index = 0
        
        # Generar estado inicial (13x13)
        # En tu proyecto final, esto se basaría en la altitud promedio de cada cuadrante
        base_state = np.random.uniform(-5.0, 15.0, (self.grid_size, self.grid_size))
        self.timeline_buffer.append(base_state.astype(np.float32))
        
        # Pre-calcular el futuro
        self._predict_future(steps_to_predict)

    def _predict_future(self, steps):
        # Aquí iría tu modelo predictivo real operando sobre la matriz 13x13
        # Para el ejemplo, simularemos un cambio progresivo de temperatura
        for _ in range(steps):
            last_state = self.timeline_buffer[-1]
            
            # Simulamos fluctuaciones de predicción
            fluctuation = np.random.uniform(-0.5, 0.5, (self.grid_size, self.grid_size))
            next_state = last_state + fluctuation
            
            self.timeline_buffer.append(next_state.astype(np.float32))
            
    def get_frame(self, index):
        # Asegurar que el índice no se salga de los límites
        safe_index = max(0, min(index, len(self.timeline_buffer) - 1))
        self.current_time_index = safe_index
        return self.timeline_buffer[self.current_time_index]