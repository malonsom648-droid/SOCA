# Guía de Uso: Generador de Matriz Social (SOCA)

Esta herramienta permite generar una matriz de impacto social a partir de reportes Excel de OpenLCA (con complemento SOCA), permitiendo filtrar por subcategorías y diferenciar automáticamente aspectos de Salud y Seguridad.

## Requisitos Previos

1.  **Python 3.10+** instalado.
2.  Librerías necesarias instaladas:
    ```bash
    pip install pandas openpyxl tk
    ```
    (O usar el archivo `requirements.txt` del repositorio).

## Ejecución de la Herramienta

Para iniciar la interfaz gráfica, ejecuta el siguiente comando en la terminal:

```bash
python gui_matrix.py
```

## Flujo de Trabajo

### 1. Selección de Carpeta
Al iniciar, la aplicación seleccionará por defecto la carpeta `Methanol SLCA` si existe.
- Puedes cambiar la carpeta pulsando el botón **"Seleccionar"**.
- La carpeta debe contener los archivos Excel exportados (e.g., `Methanol production... .xlsx`).

### 2. Filtrado por Subcategorías
El filtro **"Subcategoría"** es un menú desplegable que permite seleccionar qué impactos incluir en la matriz final.

- **Selección Múltiple**: Haz clic en el botón "Seleccionar Subcategorías..." para ver la lista.
- **Grupos**: Las categorías están organizadas por *Stakeholder* (Children, Consumer, Local Community, Society, Workers).
- **Salud y Seguridad (Health and Safety)**:
    - La herramienta detecta automáticamente si el impacto afecta a **Workers**, **Society** o **Children** y lo clasifica en la opción correspondiente (ej. `Health and Safety (Workers)`).
    - Puedes marcar individualmente cuál quieres ver.
- **Seleccionar Todo**: Si no marcas ninguna casilla (o las marcas todas), se procesarán todas las categorías disponibles.

### 3. Generar Matriz
Una vez configurado el filtro:
1.  Haz clic en **"Generar Matriz"**.
2.  La herramienta procesará todos los archivos Excel de la carpeta.
3.  Verás una barra de progreso y, al finalizar, los resultados se mostrarán en la tabla principal.

### 4. Guardar Resultados
Para exportar la tabla a un nuevo Excel:
1.  Haz clic en **"Guardar en Excel"** (se habilita tras generar la matriz).
2.  Elige el nombre y ubicación del archivo (por defecto `Social_Matrix_Results.xlsx`).
3.  El archivo generado tendrá una estructura limpia lista para análisis.

## Notas Técnicas
- **Salud y Seguridad**: El script lee la columna *Stakeholder* (Columna A del Excel original) para diferenciar entre subcategorías con el mismo nombre (ej. Health and Safety).
- **Valores**: Se extraen los valores de riesgo (VHR, HR, MR, LR, VLR) y se presentan como porcentajes (0-100).

## Solución de Problemas
- **"No se encontraron archivos Excel"**: Verifica que la carpeta seleccionada sea la correcta.
- **Tabla vacía**: Puede que el filtro seleccionado sea muy restrictivo y no haya datos para esas categorías en los archivos. Prueba a limpiar la selección.
