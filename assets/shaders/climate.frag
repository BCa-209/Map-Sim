#version 330 core
out vec4 FragColor;

in vec2 TexCoord;
in vec3 Normal;
in float MaskVal;

uniform sampler2D tempMap;
uniform int showOnlyPuno; // NUEVO: 1 = Solo Puno, 0 = Todo el mapa

void main()
{
    vec3 lightDir = normalize(vec3(0.5, 1.0, 0.3));
    float diff = max(dot(Normal, lightDir), 0.0);
    
    // Si la opción está activada (1) y estamos fuera de Puno, oscurecer
    if (showOnlyPuno == 1 && MaskVal < 0.5) {
        vec3 colorBaseFuera = vec3(0.15, 0.15, 0.17); // Gris
        vec3 ambient = 0.3 * colorBaseFuera;
        vec3 diffuse = diff * colorBaseFuera;
        FragColor = vec4(ambient + diffuse, 1.0);
    } 
    // Si la opción está desactivada (0) o estamos dentro de Puno
    else {
        vec2 cellData = texture(tempMap, TexCoord).rg;
        float temp = cellData.r;
        float flagBool = cellData.g;
        
        float normalized = clamp((temp + 5.0) / 25.0, 0.0, 1.0);
        vec3 colorCold = vec3(0.0, 0.2, 0.8);
        vec3 colorHot  = vec3(0.9, 0.1, 0.1);
        vec3 tempColor = mix(colorCold, colorHot, normalized);
        
        float intensidadAlerta = flagBool * 0.6;
        tempColor = mix(tempColor, vec3(1.0, 1.0, 1.0), intensidadAlerta);
        
        vec3 ambient = 0.3 * tempColor; 
        vec3 diffuse = diff * tempColor; 
        
        FragColor = vec4(ambient + diffuse, 1.0);
    }
}