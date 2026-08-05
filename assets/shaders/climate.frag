#version 330 core
out vec4 FragColor;

in vec2 TexCoord;
in vec3 Normal;

uniform sampler2D tempMap;

void main()
{
    // Extraemos los datos difuminados por GL_LINEAR
    vec2 cellData = texture(tempMap, TexCoord).rg;
    float temp = cellData.r;
    float flagBool = cellData.g; // Ahora esto será un degradado de 0.0 a 1.0
    
    // 1. Color base por temperatura
    float normalized = clamp((temp + 5.0) / 25.0, 0.0, 1.0);
    vec3 colorCold = vec3(0.0, 0.2, 0.8);
    vec3 colorHot  = vec3(0.9, 0.1, 0.1);
    vec3 tempColor = mix(colorCold, colorHot, normalized);
    
    // 2. Aplicar el efecto del Booleano (Alerta) con un degradado
    // En lugar de usar un "if", usamos la interpolación matemática
    // Si flagBool es alto (cerca del centro de la alerta), mezcla un 60% de blanco.
    // Si flagBool disminuye en los bordes, el blanco se desvanece gradualmente.
    float intensidadAlerta = flagBool * 0.6;
    tempColor = mix(tempColor, vec3(1.0, 1.0, 1.0), intensidadAlerta);
    
    // 3. Iluminación Topográfica
    vec3 lightDir = normalize(vec3(0.5, 1.0, 0.3));
    float diff = max(dot(Normal, lightDir), 0.0);
    
    vec3 ambient = 0.3 * tempColor; 
    vec3 diffuse = diff * tempColor; 
    
    FragColor = vec4(ambient + diffuse, 1.0);
}