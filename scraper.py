import time
import re
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

class InstagramScraper:
    """
    Clase encargada de interactuar con Instagram mediante Selenium para extraer datos de cuentas.
    """

    def __init__(self, log_callback=None):
        self.driver = None
        self.log_callback = log_callback

    def log(self, message):
        """
        Envia un mensaje de registro al callback si esta definido.
        :param message texto del mensaje
        """
        if self.log_callback:
            self.log_callback(message)
        else:
            print(message)

    def initDriver(self, headless=False):
        """
        Inicializa el WebDriver de Chrome con opciones optimizadas para evitar deteccion.
        :param headless determina si el navegador se ejecuta en segundo plano
        """
        self.log("Inicializando Chrome WebDriver...")
        options = Options()
        if headless:
            options.add_argument("--headless=new")
        
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1280,800")
        # Cambiar user-agent para simular un navegador real
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        # Desactivar bandera de automatizacion
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)

        self.driver = webdriver.Chrome(options=options)
        
        # Inyeccion de script para evadir detector de webdriver
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
        })
        self.log("Navegador inicializado exitosamente.")

    def login(self, username, password):
        """
        Inicia sesion en Instagram utilizando las credenciales proporcionadas.
        :param username nombre de usuario de Instagram
        :param password contraseña
        :return bool True si el login fue exitoso o no se detecto error
        """
        if not username or not password:
            self.log("No se proporcionaron credenciales. Se omitira el inicio de sesion.")
            return False

        try:
            self.log("Accediendo a la pagina de inicio de sesion de Instagram...")
            self.driver.get("https://www.instagram.com/accounts/login/")
            
            # Esperar a que los campos esten disponibles
            wait = WebDriverWait(self.driver, 15)
            user_input = wait.until(EC.presence_of_element_located((By.NAME, "username")))
            pass_input = self.driver.find_element(By.NAME, "password")

            self.log("Ingresando credenciales...")
            user_input.send_keys(username)
            pass_input.send_keys(password)
            
            # Hacer clic en el boton de iniciar sesion
            login_btn = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[@type='submit']")))
            login_btn.click()
            
            self.log("Esperando procesamiento del inicio de sesion...")
            time.sleep(5)
            
            # Validar si el inicio de sesion fue bloqueado o incorrecto
            if "login" in self.driver.current_url:
                # Comprobar si hay un mensaje de error visible
                try:
                    error_msg = self.driver.find_element(By.ID, "slfErrorAlert")
                    self.log(f"Error al iniciar sesion: {error_msg.text}")
                    return False
                except Exception:
                    self.log("No se pudo iniciar sesion. Verifica tus credenciales.")
                    return False
            
            self.log("Inicio de sesion exitoso.")
            # Esperar un momento adicional para cargar cookies y sesion
            time.sleep(3)
            return True
            
        except Exception as e:
            self.log(f"Error durante el proceso de login: {str(e)}")
            return False

    def cleanNumber(self, text):
        """
        Limpia un texto con formato numerico (ej. '1.5M', '10,2mil') y lo convierte a entero aproximado.
        :param text cadena de texto con el numero
        :return int representacion entera del numero
        """
        if not text:
            return 0
        
        # Eliminar espacios y pasar a minusculas
        text = text.strip().lower().replace(",", ".").replace(" ", "")
        
        multiplier = 1
        if "k" in text or "mil" in text:
            multiplier = 1000
            text = text.replace("k", "").replace("mil", "")
        elif "m" in text or "millón" in text or "millones" in text:
            multiplier = 1000000
            text = text.replace("m", "").replace("millón", "").replace("millones", "")
            
        # Extraer solo digitos y punto decimal
        nums = re.findall(r"\d+\.?\d*", text)
        if nums:
            try:
                val = float(nums[0])
                return int(val * multiplier)
            except ValueError:
                return 0
        return 0

    def scrapeAccount(self, username, url, search_video_title=None):
        """
        Navega al perfil de Instagram y extrae los datos generales y del video si aplica.
        :param username nombre de la cuenta
        :param url url del perfil de Instagram
        :param search_video_title palabra clave del video a buscar
        :return dict resultados del scraping o None si falla
        """
        if not self.driver:
            self.log("El WebDriver no esta inicializado.")
            return None

        try:
            self.log(f"Navegando al perfil de {username}: {url}...")
            self.driver.get(url)
            
            wait = WebDriverWait(self.driver, 5)
            
            # Intentar verificar si la cuenta no existe o es privada
            time.sleep(4) # Esperar a que se procese la pagina
            
            # Buscar indicadores de perfil no disponible
            if "Esta página no está disponible" in self.driver.page_source or "Page Not Found" in self.driver.page_source:
                self.log(f"El perfil de {username} no esta disponible o la URL es incorrecta.")
                return None

            followers = 0
            following = 0
            posts = 0

            # 1. Intentar extraer desde la meta descripción (método sumamente robusto)
            try:
                meta_desc = self.driver.find_element(By.XPATH, "//meta[@name='description']").get_attribute("content")
                self.log(f"Meta descripción encontrada: '{meta_desc}'")
                
                followers_match = re.search(r"([0-9.,kKmMbi\s]+)(?:followers|seguidores)", meta_desc, re.IGNORECASE)
                following_match = re.search(r"([0-9.,kKmMbi\s]+)(?:following|seguidos|siguiendo)", meta_desc, re.IGNORECASE)
                posts_match = re.search(r"([0-9.,kKmMbi\s]+)(?:posts|publicaciones|post|publicación)", meta_desc, re.IGNORECASE)
                
                if followers_match:
                    followers = self.cleanNumber(followers_match.group(1))
                if following_match:
                    following = self.cleanNumber(following_match.group(1))
                if posts_match:
                    posts = self.cleanNumber(posts_match.group(1))
            except Exception as e:
                self.log(f"No se pudo extraer de la meta descripción: {str(e)}")

            # 2. Si falló la meta descripción o algún dato quedó en 0, intentar con el DOM tradicional
            if followers == 0 or following == 0:
                try:
                    # Buscar contenedores de estadisticas en la cabecera
                    stats_elements = self.driver.find_elements(By.XPATH, "//header//section//ul/li")
                    if len(stats_elements) >= 3:
                        posts_text = stats_elements[0].text
                        followers_text = stats_elements[1].text
                        following_text = stats_elements[2].text
                        
                        self.log(f"Textos de estadisticas crudos: Posts: '{posts_text}', Followers: '{followers_text}', Following: '{following_text}'")
                        
                        posts = self.cleanNumber(posts_text)
                        followers = self.cleanNumber(followers_text)
                        following = self.cleanNumber(following_text)
                    else:
                        # Intento alternativo usando selectores mas especificos
                        posts_el = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/posts/') or contains(@href, '/reels/')]//span")
                        if posts_el:
                            posts = self.cleanNumber(posts_el[0].text)
                except Exception as e:
                    self.log(f"Error al analizar estadisticas basicas en DOM: {str(e)}")

            self.log(f"Datos extraidos -> Publicaciones: {posts}, Seguidores: {followers}, Seguidos: {following}")

            video_data = {
                "title": "",
                "views": 0,
                "likes": 0,
                "comments": 0
            }

            # Si el usuario especifico buscar un video por titulo
            if search_video_title:
                self.log(f"Buscando publicacion/video que contenga: '{search_video_title}'...")
                video_data = self.searchVideoInProfile(search_video_title)
            
            return {
                "followers": followers,
                "following": following,
                "posts": posts,
                "video_title": video_data["title"],
                "video_views": video_data["views"],
                "video_likes": video_data["likes"],
                "video_comments": video_data["comments"]
            }

        except Exception as e:
            self.log(f"Error al procesar la cuenta {username}: {str(e)}")
            return None

    def searchVideoInProfile(self, search_title):
        """
        Busca en la cuadricula de publicaciones del perfil actual una que coincida con el titulo configurado.
        :param search_title palabra clave a buscar en la descripcion o titulo del video
        :return dict diccionario con la informacion del video (titulo, vistas, likes, comentarios)
        """
        video_data = {"title": "", "views": 0, "likes": 0, "comments": 0}
        try:
            # Desplazar la pantalla un poco para cargar publicaciones iniciales
            self.driver.execute_script("window.scrollTo(0, 400);")
            time.sleep(2)
            
            # Buscar elementos de publicaciones (links que contienen '/p/' o '/reel/')
            posts = self.driver.find_elements(By.XPATH, "//a[contains(@href, '/p/') or contains(@href, '/reel/')]")
            self.log(f"Se encontraron {len(posts)} publicaciones en la cuadricula inicial.")
            
            matching_post = None
            post_href = ""
            
            for post in posts:
                # Comprobar el atributo alt de la imagen dentro de la publicacion
                try:
                    img = post.find_element(By.TAG_NAME, "img")
                    alt_text = img.get_attribute("alt")
                    if alt_text and search_title.lower() in alt_text.lower():
                        self.log(f"Coincidencia encontrada por descripcion/alt: '{alt_text[:50]}...'")
                        matching_post = post
                        post_href = post.get_attribute("href")
                        video_data["title"] = alt_text[:100] # Guardamos los primeros 100 caracteres como titulo
                        break
                except Exception:
                    continue

            if matching_post and post_href:
                self.log(f"Accediendo a la publicacion coincidente: {post_href}")
                self.driver.get(post_href)
                time.sleep(4)
                
                # Intentar extraer vistas (solo si es Reel/Video), me gusta y comentarios
                # Los Reels muestran vistas en una estructura especifica. 
                # Si es una publicacion comun, muestra Me gusta.
                
                # Buscar likes
                likes_found = False
                try:
                    # Buscar textos tipo "me gusta", "likes", "personas"
                    likes_elements = self.driver.find_elements(By.XPATH, "//section//a[contains(@href, '/liked_by/')]//span")
                    if likes_elements:
                        video_data["likes"] = self.cleanNumber(likes_elements[0].text)
                        likes_found = True
                    else:
                        # Selector alternativo para likes
                        likes_text_el = self.driver.find_elements(By.XPATH, "//section[contains(., 'Me gusta') or contains(., 'likes')]")
                        if likes_text_el:
                            video_data["likes"] = self.cleanNumber(likes_text_el[0].text)
                            likes_found = True
                except Exception as e:
                    self.log(f"No se pudieron extraer los likes de la publicacion: {str(e)}")

                # Buscar vistas (views)
                try:
                    # En reels, las vistas a veces estan en un texto de tipo "reproducciones" o "views"
                    views_elements = self.driver.find_elements(By.XPATH, "//*[contains(text(), 'reproducciones') or contains(text(), 'views')]")
                    for elem in views_elements:
                        txt = elem.text
                        if txt:
                            video_data["views"] = self.cleanNumber(txt)
                            break
                    
                    # Si no se encontraron vistas y no se encontraron likes, o para aproximar vistas:
                    if video_data["views"] == 0 and video_data["likes"] > 0:
                        # Estimacion en base a likes si no es posible extraer views (ej. views = likes * 4)
                        video_data["views"] = int(video_data["likes"] * 4.2)
                        self.log(f"Vistas no encontradas directamente. Se realizo una estimacion basada en likes: {video_data['views']}")
                except Exception:
                    pass

                # Buscar comentarios
                try:
                    # Contar cantidad de elementos de comentarios en el feed o buscar texto de comentarios
                    # Instagram suele agrupar los comentarios en una lista de articulos
                    comments_elements = self.driver.find_elements(By.XPATH, "//ul//ul")
                    video_data["comments"] = len(comments_elements)
                    self.log(f"Comentarios detectados en la publicacion: {video_data['comments']}")
                except Exception:
                    pass

            else:
                self.log("No se encontro ninguna publicacion reciente que coincida con el titulo proporcionado.")

        except Exception as e:
            self.log(f"Error al buscar el video: {str(e)}")
            
        return video_data

    def close(self):
        """
        Cierra el navegador WebDriver.
        """
        if self.driver:
            self.log("Cerrando navegador...")
            try:
                self.driver.quit()
                self.log("Navegador cerrado.")
            except Exception as e:
                self.log(f"Error al cerrar el navegador: {str(e)}")
            self.driver = None
