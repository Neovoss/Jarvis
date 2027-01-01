import os

from tools import apps, camera, files, health, screen, system
from tools.watch import watcher

TOOL_SCHEMAS = [
    {
        "name": "open_path",
        "description": "Bir dosya, klasör veya kısayolu varsayılan programla açar.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Açılacak dosya/klasör yolu"}},
            "required": ["path"],
        },
    },
    {
        "name": "open_app",
        "description": "Adı verilen bir uygulamayı başlatır (örn. chrome, notepad).",
        "input_schema": {
            "type": "object",
            "properties": {"app_name": {"type": "string", "description": "Başlatılacak uygulamanın adı/komutu"}},
            "required": ["app_name"],
        },
    },
    {
        "name": "search_files",
        "description": "Bir klasör altında isminde verilen metni içeren dosyaları arar.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Aranacak dosya adı parçası"},
                "root": {"type": "string", "description": "Aramanın başlayacağı klasör"},
            },
            "required": ["query", "root"],
        },
    },
    {
        "name": "move_file",
        "description": "Bir dosyayı başka bir konuma taşır.",
        "input_schema": {
            "type": "object",
            "properties": {
                "source": {"type": "string", "description": "Taşınacak dosyanın tam yolu"},
                "destination": {"type": "string", "description": "Hedef tam yol"},
            },
            "required": ["source", "destination"],
        },
    },
    {
        "name": "rename_file",
        "description": "Bir dosyayı yeniden adlandırır.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Yeniden adlandırılacak dosyanın tam yolu"},
                "new_name": {"type": "string", "description": "Yeni dosya adı (yol olmadan)"},
            },
            "required": ["path", "new_name"],
        },
    },
    {
        "name": "delete_file",
        "description": "Bir dosyayı Geri Dönüşüm Kutusu'na gönderir.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "Silinecek dosyanın tam yolu"}},
            "required": ["path"],
        },
    },
    {
        "name": "set_volume",
        "description": "Sistem ses seviyesini yüzde olarak ayarlar.",
        "input_schema": {
            "type": "object",
            "properties": {"percent": {"type": "integer", "description": "0-100 arası ses seviyesi"}},
            "required": ["percent"],
        },
    },
    {
        "name": "set_brightness",
        "description": "Ekran parlaklığını yüzde olarak ayarlar.",
        "input_schema": {
            "type": "object",
            "properties": {"percent": {"type": "integer", "description": "0-100 arası parlaklık"}},
            "required": ["percent"],
        },
    },
    {
        "name": "shutdown_system",
        "description": "Bilgisayarı kapatır.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "restart_system",
        "description": "Bilgisayarı yeniden başlatır.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "set_wifi",
        "description": "Wi-Fi'ı açar veya kapatır.",
        "input_schema": {
            "type": "object",
            "properties": {"enabled": {"type": "boolean", "description": "true: aç, false: kapat"}},
            "required": ["enabled"],
        },
    },
    {
        "name": "list_processes",
        "description": "Şu anda çalışan işlemlerin adlarını listeler.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "kill_process",
        "description": "Adı verilen çalışan işlemi sonlandırır.",
        "input_schema": {
            "type": "object",
            "properties": {"name": {"type": "string", "description": "Sonlandırılacak işlemin adı (örn. notepad.exe)"}},
            "required": ["name"],
        },
    },
    {
        "name": "look_at_screen",
        "description": (
            "Ekranın görüntüsünü alır. Yalnızca kullanıcı ekranda görünen bir şeyi sorduğunda "
            "ya da ekranda bir yere tıklamanı istediğinde kullan."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"monitor": {"type": "integer", "description": "Ekran numarası; 1 ana ekran (varsayılan)"}},
        },
    },
    {
        "name": "click_screen",
        "description": (
            "Son ekran görüntüsündeki bir noktaya tıklar. Önce look_at_screen kullan; "
            "x ve y o görüntünün piksel koordinatlarıdır. Hedefin tam ortasını ver."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "x": {"type": "integer"},
                "y": {"type": "integer"},
                "target": {"type": "string", "description": "Tıklanacak öğe, üzerindeki yazıyla (örn. Gönder düğmesi)"},
                "consequential": {
                    "type": "boolean",
                    "description": (
                        "Tıklama geri alınması zor bir şey yapıyorsa true: silme, gönderme, "
                        "paylaşma, satın alma, ödeme, kurma/kaldırma, onay verme"
                    ),
                },
                "button": {"type": "string", "enum": ["left", "right"]},
                "double": {"type": "boolean", "description": "Çift tıklama"},
            },
            "required": ["x", "y", "target", "consequential"],
        },
    },
    {
        "name": "type_text",
        "description": (
            "Ekranda odaktaki alana metin yazar. Önce click_screen ile yazılacak alana tıkla. "
            "Enter'a basmaz; var olan metni silmez (değiştirmek için önce ctrl+a)."
        ),
        "input_schema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    },
    {
        "name": "press_keys",
        "description": "Öndeki pencerede tuşa ya da kısayola basar (örn. enter, tab, ctrl+s, page down).",
        "input_schema": {
            "type": "object",
            "properties": {
                "keys": {"type": "string", "description": "Artıyla birleştirilmiş İngilizce tuş adları"},
                "consequential": {
                    "type": "boolean",
                    "description": "Geri alınması zor bir şey yapıyorsa true: mesaj/form gönderme, silme, satın alma",
                },
            },
            "required": ["keys", "consequential"],
        },
    },
    {
        "name": "scroll_screen",
        "description": "Ekrandaki sayfayı kaydırır. Negatif aşağı, pozitif yukarı; 5 yaklaşık yarım sayfa.",
        "input_schema": {
            "type": "object",
            "properties": {"amount": {"type": "integer"}},
            "required": ["amount"],
        },
    },
    {
        "name": "start_watch",
        "description": (
            "Ekranı ya da web kamerasını arka planda sürekli izler ve beklenen şey olunca "
            "kullanıcıya sesli haber verir (örn. 'indirme bitince söyle', 'hata çıkarsa uyar', "
            "'odaya biri girerse haber ver'). Hemen döner; beklemene gerek yok. Yalnızca "
            "kullanıcı izlemeni ya da haber vermeni istediğinde kullan."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "source": {"type": "string", "enum": ["screen", "camera"]},
                "what": {"type": "string", "description": "Görüntüde beklenen şey, açık ve eksiksiz"},
                "monitor": {"type": "integer", "description": "Ekran numarası; 1 ana ekran (varsayılan)"},
                "minutes": {"type": "integer", "description": "En fazla kaç dakika sürsün (varsayılan 60)"},
                "repeat": {"type": "boolean", "description": "true: her olduğunda; false: ilk seferde haber verip biter"},
            },
            "required": ["source", "what"],
        },
    },
    {
        "name": "stop_watch",
        "description": "Süren ekran/kamera izlemesini durdurur. source verilmezse hepsini durdurur.",
        "input_schema": {
            "type": "object",
            "properties": {"source": {"type": "string", "enum": ["screen", "camera"]}},
        },
    },
    {
        "name": "look_at_camera",
        "description": (
            "Web kamerasından tek bir görüntü alır. Yalnızca kullanıcı kameradan bakmanı ya da "
            "kendisini/odayı görmeni açıkça isterse kullan."
        ),
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "system_status",
        "description": "İşlemci, bellek, ekran kartı (sıcaklık dahil) ve disklerin o anki durumunu verir.",
        "input_schema": {"type": "object", "properties": {}},
    },
]

# Sonrasında ekranın yeni hâli modele gösterilir.
VIEWS = {"look_at_screen", "look_at_camera"}  # görüntü döndürenler
SCREEN_ACTIONS = {"click_screen", "type_text", "press_keys", "scroll_screen"}

TOOL_DISPATCH = {
    "open_path": lambda args: apps.open_path(args["path"]),
    "open_app": lambda args: apps.open_app(args["app_name"]),
    "search_files": lambda args: files.search_files(args["query"], args.get("root", os.path.expanduser("~"))),
    "move_file": lambda args: files.move_file(args["source"], args["destination"]),
    "rename_file": lambda args: files.rename_file(args["path"], args["new_name"]),
    "delete_file": lambda args: files.delete_file(args["path"]),
    "set_volume": lambda args: system.set_volume(args["percent"]),
    "set_brightness": lambda args: system.set_brightness(args["percent"]),
    "shutdown_system": lambda args: system.shutdown_system(),
    "restart_system": lambda args: system.restart_system(),
    "set_wifi": lambda args: system.set_wifi(args["enabled"]),
    "list_processes": lambda args: "\n".join(system.list_processes()),
    "kill_process": lambda args: system.kill_process(args["name"]),
    "look_at_screen": lambda args: screen.look(args.get("monitor", 1)),
    "click_screen": lambda args: screen.click(
        args["x"], args["y"], args["target"], args.get("button", "left"), args.get("double", False)
    ),
    "type_text": lambda args: screen.type_text(args["text"]),
    "press_keys": lambda args: screen.press_keys(args["keys"]),
    "scroll_screen": lambda args: screen.scroll(args["amount"]),
    "start_watch": lambda args: watcher.start(
        args["source"], args["what"], args.get("monitor", 1), args.get("minutes", 60), args.get("repeat", False)
    ),
    "stop_watch": lambda args: watcher.stop(args.get("source")),
    "look_at_camera": lambda args: camera.look(),
    "system_status": lambda args: health.report(),
}


def execute_tool(name: str, tool_input: dict) -> str | list:
    """Metin, ekran görüntüsünde ise API içerik bloklarının listesini döner."""
    handler = TOOL_DISPATCH.get(name)
    if handler is None:
        return f"Bilinmeyen araç: {name}"
    try:
        result = handler(tool_input)
        return result if name in VIEWS else str(result)
    except Exception as exc:  # noqa: BLE001 - tool hatası kullanıcıya Türkçe bildirilir
        return f"İşlem sırasında hata oluştu: {exc}"
