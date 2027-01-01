import os

from tools import apps, files, system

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
]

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
}


def execute_tool(name: str, tool_input: dict) -> str:
    handler = TOOL_DISPATCH.get(name)
    if handler is None:
        return f"Bilinmeyen araç: {name}"
    try:
        return str(handler(tool_input))
    except Exception as exc:  # noqa: BLE001 - tool hatası kullanıcıya Türkçe bildirilir
        return f"İşlem sırasında hata oluştu: {exc}"
