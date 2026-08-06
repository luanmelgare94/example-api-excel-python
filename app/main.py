from fastapi import FastAPI
from routers import excel, excepcion_entrega  # Importar el módulo del router

app = FastAPI(
    title="API Multimódulo en Vercel",
    description="API modularizada para procesar archivos y otros servicios."
)

# Incluir las rutas de Excel
app.include_router(excel.router)
app.include_router(excepcion_entrega.router)

# Cuando tengas otro archivo, por ejemplo usuarios.py:
# app.include_router(usuarios.router)