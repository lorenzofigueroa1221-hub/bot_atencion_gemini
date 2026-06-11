import os
from datetime import datetime
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

EXCEL_PATH = "reservas_multinet.xlsx"

HOJAS = {
    "wifi":       "WiFi",
    "camaras":    "Camaras",
    "multimedia": "Multimedia",
    "pagos":      "Pagos",
}

COLUMNAS = {
    "wifi": [
        "Fecha y hora", "Nombre", "Telefono", "Direccion",
        "Google Maps", "Plan", "Forma de pago", "Comprobante", "Estado"
    ],
    "camaras": [
        "Fecha y hora", "Nombre", "Telefono", "Direccion",
        "Google Maps", "Cant. camaras", "Forma de pago", "Comprobante", "Estado"
    ],
    "multimedia": [
        "Fecha y hora", "Nombre", "Telefono", "Direccion",
        "Google Maps", "Forma de pago", "Comprobante", "Estado"
    ],
    "pagos": [
        "Fecha y hora", "Nombre", "Telefono", "Servicio",
        "Monto", "Comprobante", "Estado"
    ],
}

COLOR_HEADER  = "1F4E79"
COLOR_REVISAR = "FFF2CC"
COLOR_OK      = "E2EFDA"
COLOR_PEND    = "FCE4D6"

thin  = Side(style="thin", color="BFBFBF")
borde = Border(left=thin, right=thin, top=thin, bottom=thin)


def _crear_libro():
    wb = Workbook()
    wb.remove(wb.active)
    for clave, nombre in HOJAS.items():
        ws = wb.create_sheet(nombre)
        _escribir_encabezados(ws, COLUMNAS[clave])
    wb.save(EXCEL_PATH)


def _escribir_encabezados(ws, columnas):
    for col, titulo in enumerate(columnas, start=1):
        cell = ws.cell(row=1, column=col, value=titulo)
        cell.font      = Font(bold=True, color="FFFFFF", name="Arial", size=11)
        cell.fill      = PatternFill("solid", fgColor=COLOR_HEADER)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border    = borde
        ws.column_dimensions[cell.column_letter].width = max(18, len(titulo) + 4)
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "A2"


def _cargar_libro():
    if not os.path.exists(EXCEL_PATH):
        _crear_libro()
    return load_workbook(EXCEL_PATH)


def _colorear_fila(ws, fila, estado):
    color = COLOR_REVISAR if estado == "A revisar" else \
            COLOR_OK      if estado == "Confirmado"  else \
            COLOR_PEND
    for cell in ws[fila]:
        cell.fill      = PatternFill("solid", fgColor=color)
        cell.border    = borde
        cell.alignment = Alignment(vertical="center", wrap_text=True)


def _proxima_fila(ws):
    return ws.max_row + 1


def guardar_reserva_wifi(datos: dict):
    wb    = _cargar_libro()
    ws    = wb[HOJAS["wifi"]]
    fila  = _proxima_fila(ws)
    estado = "A revisar" if datos.get("comprobante_url") else "Pendiente"
    valores = [
        datetime.now().strftime("%d/%m/%Y %H:%M"),
        datos.get("nombre", ""),
        datos.get("telefono", ""),
        datos.get("direccion_texto", ""),
        datos.get("maps_url", ""),
        datos.get("plan", ""),
        datos.get("forma_pago", ""),
        datos.get("comprobante_url", ""),
        estado,
    ]
    for col, val in enumerate(valores, start=1):
        ws.cell(row=fila, column=col, value=val)
    _colorear_fila(ws, fila, estado)
    wb.save(EXCEL_PATH)


def guardar_reserva_camaras(datos: dict):
    wb    = _cargar_libro()
    ws    = wb[HOJAS["camaras"]]
    fila  = _proxima_fila(ws)
    estado = "A revisar" if datos.get("comprobante_url") else "Pendiente"
    valores = [
        datetime.now().strftime("%d/%m/%Y %H:%M"),
        datos.get("nombre", ""),
        datos.get("telefono", ""),
        datos.get("direccion_texto", ""),
        datos.get("maps_url", ""),
        datos.get("cantidad_camaras", ""),
        datos.get("forma_pago", ""),
        datos.get("comprobante_url", ""),
        estado,
    ]
    for col, val in enumerate(valores, start=1):
        ws.cell(row=fila, column=col, value=val)
    _colorear_fila(ws, fila, estado)
    wb.save(EXCEL_PATH)


def guardar_reserva_multimedia(datos: dict):
    wb    = _cargar_libro()
    ws    = wb[HOJAS["multimedia"]]
    fila  = _proxima_fila(ws)
    estado = "A revisar" if datos.get("comprobante_url") else "Pendiente"
    valores = [
        datetime.now().strftime("%d/%m/%Y %H:%M"),
        datos.get("nombre", ""),
        datos.get("telefono", ""),
        datos.get("direccion_texto", ""),
        datos.get("maps_url", ""),
        datos.get("forma_pago", ""),
        datos.get("comprobante_url", ""),
        estado,
    ]
    for col, val in enumerate(valores, start=1):
        ws.cell(row=fila, column=col, value=val)
    _colorear_fila(ws, fila, estado)
    wb.save(EXCEL_PATH)


def guardar_pago(datos: dict):
    wb    = _cargar_libro()
    ws    = wb[HOJAS["pagos"]]
    fila  = _proxima_fila(ws)
    estado = "A revisar" if datos.get("comprobante_url") else "Pendiente"
    valores = [
        datetime.now().strftime("%d/%m/%Y %H:%M"),
        datos.get("nombre", ""),
        datos.get("telefono", ""),
        datos.get("servicio", ""),
        datos.get("monto", ""),
        datos.get("comprobante_url", ""),
        estado,
    ]
    for col, val in enumerate(valores, start=1):
        ws.cell(row=fila, column=col, value=val)
    _colorear_fila(ws, fila, estado)
    wb.save(EXCEL_PATH)