import json
import numpy as np

class MultiModelJSONLoader:
    def __init__(self):
        self.grid_size = 13
        # Diccionario para almacenar la línea de tiempo de cada modelo
        self.models_data = {}
        
        # Nombres de los modelos y sus respectivos archivos JSON
        self.model_files = {
            "Random Forest": "assets/data/pred_rf.json",
            "XGBoost": "assets/data/pred_xgboost.json",
            "SVM": "assets/data/pred_svm.json",
            "LSTM": "assets/data/pred_lstm.json",
            "Redes Neuronales (MLP)": "assets/data/pred_mlp.json",
            "Ensamble": "assets/data/pred_ensamble.json"
        }
        
        # Cargar todos los modelos al iniciar
        for name, filepath in self.model_files.items():
            self.models_data[name] = self._load_single_json(filepath)
            
        self.active_model_name = list(self.model_files.keys())[0]

    def _load_single_json(self, filepath):
        timeline = []
        try:
            with open(filepath, 'r') as f:
                data = json.load(f)
                
            # Procesar cada bloque temporal (cada 3 horas)
            for step_data in data['predicciones']:
                frame_matrix = np.zeros((self.grid_size, self.grid_size, 2), dtype=np.float32)
                for celda in step_data['datos']:
                    x, y = celda['x'], celda['y']
                    frame_matrix[y, x, 0] = celda['temp']
                    frame_matrix[y, x, 1] = 1.0 if celda['bool'] else 0.0
                timeline.append(frame_matrix)
        except Exception as e:
            # Fallback en caso de que aún no hayas creado algún JSON
            print(f"Aviso: No se pudo cargar {filepath}. Generando datos vacíos.")
            for _ in range(17): # 0 hasta 48 hrs (16 pasos)
                timeline.append(np.zeros((self.grid_size, self.grid_size, 2), dtype=np.float32))
                
        return timeline

    def get_frame(self, model_name, time_index):
        timeline = self.models_data[model_name]
        safe_index = max(0, min(time_index, len(timeline) - 1))
        return timeline[safe_index]
    
    def get_model_names(self):
        return list(self.model_files.keys())