import os
import sys
from pathlib import Path
import time
from playwright.sync_api import sync_playwright
import tkinter as tk
from tkinter import messagebox

def subir_a_odoo():
    root = tk.Tk()
    root.withdraw()
    
    print("[Odoo] Iniciando proceso de subida...")
    
    if getattr(sys, 'frozen', False):
        script_dir = os.path.dirname(os.path.abspath(sys.executable))
    else:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        
    config_file = Path(script_dir) / "path_config.txt"
    
    if not config_file.exists():
        messagebox.showerror("Error Odoo", "No se encontró el archivo de ruta del ZIP (path_config.txt).")
        return
        
    with open(config_file, "r", encoding="utf-8") as f:
        ruta_config = f.read().strip()
        
    if not os.path.exists(ruta_config):
        messagebox.showerror("Error Odoo", f"No se encontró el archivo ZIP en la ruta:\n{ruta_config}")
        return

    # Detectar todos los archivos .zip descargados en la misma carpeta
    carpeta_descargas = Path(ruta_config).parent
    archivos_zip = sorted(
        [p for p in carpeta_descargas.glob("*.zip") if p.is_file()],
        key=lambda p: p.stat().st_mtime
    )
    
    if not archivos_zip:
        archivos_zip = [Path(ruta_config)]

    total_archivos = len(archivos_zip)
    print(f"[Odoo] Se detectaron {total_archivos} archivo(s) ZIP para subir.")

    with sync_playwright() as p:
        try:
            browser = p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            context = browser.contexts[0]
            page = context.new_page()
            page.bring_to_front()
            
            # 1. Ir directamente al tablero de Contabilidad en Odoo
            print("[Odoo] Abriendo módulo de Contabilidad...")
            page.goto(
                "https://finetic.odoosoluciones.com/web#view_type=kanban&model=account.journal&menu_id=150&action=198",
                wait_until="domcontentloaded"
            )
            
            menu_comprobantes = page.locator("a.dropdown-toggle:visible:has-text('Comprobantes Electrónicos')").first
            menu_comprobantes.wait_for(state="visible", timeout=20000)
            time.sleep(1)

            # 2. Recorrer cada archivo ZIP detectado y subirlo uno por uno
            for indice, archivo_actual in enumerate(archivos_zip, start=1):
                nombre_actual = archivo_actual.name
                print(f"[Odoo] ({indice}/{total_archivos}) Subiendo archivo: {nombre_actual}")
                
                # Clic en Comprobantes Electrónicos
                menu_comprobantes.wait_for(state="visible", timeout=15000)
                menu_comprobantes.click()
                time.sleep(1)
                
                # Clic en Cargar ZIP Compr Electronicos
                opcion_zip = page.locator("a:visible:has-text('Cargar ZIP')").first
                opcion_zip.wait_for(state="visible", timeout=5000)
                opcion_zip.click()
                
                # Adjuntar el archivo ZIP actual en el input nativo de Odoo
                input_odoo = page.locator("input.o_form_input_file[name='ufile']").last
                input_odoo.wait_for(state="attached", timeout=10000)
                time.sleep(1)
                
                input_odoo.set_input_files(str(archivo_actual))
                time.sleep(3)
                
                # Clic en el botón Importar
                btn_importar = page.locator("div.modal-content:visible button:has-text('Importar')").last
                btn_importar.wait_for(state="visible", timeout=5000)
                btn_importar.click()
                
                # Esperar a que termine de procesar la importación en Odoo
                time.sleep(4)
                
                # Si todavía quedan más archivos por subir, avisar cuál sigue
                if indice < total_archivos:
                    siguiente_nombre = archivos_zip[indice].name
                    messagebox.showinfo(
                        "Odoo - Siguiente Archivo",
                        f"Se subió el archivo '{nombre_actual}' ({indice} de {total_archivos}).\n\n"
                        f"Ahora se subirá el siguiente archivo: '{siguiente_nombre}'."
                    )

            # 3. Quitar todos los filtros y agrupaciones de la barra de búsqueda al finalizar todo
            print("[Odoo] Limpiando filtros de la barra de búsqueda...")
            while page.locator(".o_searchview .o_facet_remove:visible").count() > 0:
                page.locator(".o_searchview .o_facet_remove:visible").first.click()
                time.sleep(0.5)
            
            # 4. Mensaje final
            if total_archivos == 1:
                messagebox.showinfo(
                    "Odoo - Finalizado",
                    f"Se subió el archivo '{archivos_zip[0].name}' correctamente. Fin."
                )
            else:
                messagebox.showinfo(
                    "Odoo - Finalizado",
                    f"Se subieron la cantidad de {total_archivos} archivos correctamente. Fin."
                )
                
            print("[Odoo] ¡Todos los archivos fueron subidos con éxito!")
            
        except Exception as e:
            messagebox.showerror("Error Odoo", f"Ocurrió un error al subir a Odoo:\n{e}")

if __name__ == "__main__":
    subir_a_odoo()