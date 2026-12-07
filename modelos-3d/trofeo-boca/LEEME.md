# Trofeo columna Boca (sin bandera de Uruguay) – 25 cm

Archivos STL (milímetros, Z hacia arriba, todas las piezas comparten coordenadas para importarlas juntas como multicolor):

- `trofeo/trofeo_amarillo_PETG.stl` – discos y vértebras amarillas, sacro, borde y estrellas del escudo, letras CABJ, placa
- `trofeo/trofeo_azul.stl` – vértebras y discos azules, campo del escudo, texto de la placa
- `trofeo/trofeo_base_marron.stl` – base, escalón y varilla de soporte
- `trofeo/trofeo_completo_1color.stl` – todo junto en una sola pieza
- `solo-columna/` – solo el hueso (columna + sacro), escalada a 25 cm de alto

Rebanado con PrusaSlicer 2.7: capa 0,2 mm, boquilla 0,4, 3 perímetros, 15 % gyroid, soportes orgánicos, PETG 1,27 g/cm³. Perfiles en `perfiles/`.
`generar_modelo.py` regenera todo: `python3 generar_modelo.py <carpeta_salida>`.
