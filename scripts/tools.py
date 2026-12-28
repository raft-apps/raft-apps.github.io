"""Which ready-made tools (OCR, object detection, speech to text...) a project
contains, what each one is used for and which languages it can handle.

A tool is listed only with real evidence:
  - the project depends on a known library for it, or
  - the author names it in the description or topics, or
  - the README names it AND the code has files named after it.
"""
import json
import re

ALL = ["en", "ro", "es", "pt", "fr", "de", "it", "pl", "tr", "ru", "zh", "ja"]
LATIN = [x for x in ALL if x not in ("ru", "zh", "ja")]


def rx(text):
    return re.compile(text, re.I)


# id: (theme, words that name it, file names that hold it, [(library, pattern in dependency files)])
TOOLS = {
    # ---- pictures
    "ocr": ("images", r"\bocr\b(?![- ]?free)|text recognition|recogni[sz]e text|文字识别|文字提取|光学字符",
            r"ocr|text[_-]?recogni|tesseract", [
                ("Tesseract", r"tesseract|tesserocr|leptess|gosseract|tess-two"),
                ("PaddleOCR", r"paddle-?ocr|ppocr|pp-ocr"), ("RapidOCR", r"rapid-?ocr"), ("EasyOCR", r"easyocr"),
                ("ML Kit", r"mlkit[:_-](google_mlkit_)?text-?_?recognition|play-services-mlkit-text-recognition"),
                ("docTR", r"python-doctr|\bdoctr\b"), ("Surya", r"surya-ocr"), ("OCRmyPDF", r"ocrmypdf"),
                ("Manga OCR", r"manga-?ocr"), ("Docling", r"\bdocling\b"), ("Marker", r"marker-pdf"),
                ("MinerU", r"\bmineru\b|magic-pdf"), ("ocrs", r"^\s*ocrs\s*="), ("Pix2Text", r"pix2te?xt?")]),
    "objects": ("images", r"object[- ]detect\w*|detect\w* objects|\byolo ?v?\d+|\byolo[ -](model|detect|based|object|infer|train)\w*|yolo ?(推理|模型|目标|检测|识别)|目标检测|物体检测|物体识别|物体の検出",
                r"yolo(?![_-]?(mode|session|policy|temp|flag|approv|confirm))|object[_-]?detect|(^|/)detector", [
                    ("YOLO", r"ultralytics|\byolo(v?\d+|dotnet|sharp)\b"), ("RF-DETR", r"rfdetr|rf-detr"),
                    ("Detectron2", r"detectron2"), ("COCO-SSD", r"coco-ssd"), ("Supervision", r"^\W*supervision\b"),
                    ("ML Kit", r"mlkit[:_-](google_mlkit_)?object-?_?detection"), ("Grounding DINO", r"grounding-?dino")]),
    "faces": ("images", r"face[- ](detect|recogni)\w*|facial recognition|人脸(检测|识别)", r"face[_-]?(detect|recogni|embed)", [
        ("InsightFace", r"insightface"), ("face-api", r"face-api"), ("face_recognition", r"face[_-]recognition"),
        ("ML Kit", r"mlkit[:_-](google_mlkit_)?face-?_?detection")]),
    "motion": ("images", r"pose (estimation|detect\w*)|hand[- ]track\w*|gesture recogni\w*|姿态(估计|识别)|手势识别",
               r"pose[_-]?(estim|detect|track|land)|hand[_-]?(track|land)|gesture[_-]?recogn", [
                   ("MediaPipe", r"mediapipe"), ("ML Kit", r"mlkit[:_-](google_mlkit_)?pose-?_?detection"), ("OpenPose", r"openpose")]),
    "cutout": ("images", r"background remov\w*|remov\w* (the )?(image )?background|抠图|去除?背景|背景移除",
               r"remove[_-]?(bg|background)|background[_-]?remov|rembg|matting", [
                   ("rembg", r"\brembg\b"), ("IMG.LY", r"@imgly/background-removal"), ("RMBG", r"\brmbg\b"),
                   ("Segment Anything", r"segment-anything|\bsam-?2\b"), ("ML Kit", r"mlkit[:_-](google_mlkit_)?(selfie|subject)-?_?segmentation")]),
    "upscale": ("images", r"\bupscal\w+|super[- ]resolution|超分(辨率)?|画质增强", r"upscal|super[_-]?res|esrgan", [
        ("Real-ESRGAN", r"real-?esrgan|\besrgan"), ("Waifu2x", r"waifu2x"), ("Upscaler.js", r"\"upscaler\"")]),
    "image-gen": ("images", r"image generation|generat\w+ images|text[- ]to[- ]image|stable diffusion|comfyui|文生图|图像生成|ai ?绘画",
                  r"image[_-]?gen|text[_-]?to[_-]?image|diffusion|comfyui", [
                      ("Diffusers", r"^\W*diffusers\b"), ("ComfyUI", r"comfyui"), ("stable-diffusion.cpp", r"stable-diffusion")]),
    "image-edit": ("images", r"(image|photo|picture)s? (edit\w*|convert\w*|compress\w*|resiz\w*)|(edit|convert|compress|resize) (your )?(images|photos)|raw photo|图片(编辑|压缩|转换)",
                   r"image[_-]?(edit|process|convert|compress|filter)", [
                       ("OpenCV", r"opencv"), ("Sharp", r"\"sharp\""), ("ImageMagick", r"imagemagick|\bwand\b"),
                       ("Pillow", r"^\W*pillow\b"), ("libvips", r"pyvips|libvips"), ("Fabric.js", r"\"fabric\""), ("Konva", r"\"(react-)?konva\"")]),
    "codes": ("images", r"\bqr[- ]?codes?\b|barcode\w*|二维码|条形码", r"qr[_-]?(code|scan)|barcode", [
        ("ZXing", r"zxing|rxing"), ("ZBar", r"\bzbar|pyzbar"), ("ML Kit", r"mlkit[:_-](google_mlkit_)?barcode|mobile_scanner"),
        ("html5-qrcode", r"html5-qrcode"), ("QR", r"\"qrcode[\w.-]*\"|^\W*(qrcode|segno)\b|qr_flutter|^qrcode")]),
    # ---- documents
    "pdf": ("documents", r"\bpdfs?\b", r"(^|[/_-])pdf", [
        ("PDF.js", r"pdfjs-dist|react-pdf\"|pdf\.js"), ("pdf-lib", r"pdf-lib"), ("PyMuPDF", r"pymupdf|\bfitz\b"),
        ("pypdf", r"\bpypdf\d?\b"), ("pdfplumber", r"pdfplumber"), ("PDFium", r"pdfium"), ("lopdf", r"\blopdf\b"),
        ("iText", r"itextpdf|\bitext\b"), ("PDFKit", r"\"pdfkit\""), ("jsPDF", r"jspdf"), ("ReportLab", r"reportlab"),
        ("WeasyPrint", r"weasyprint"), ("PDFBox", r"pdfbox"), ("QuestPDF", r"questpdf")]),
    "office-files": ("documents", r"\b(docx|xlsx|pptx)\b|(word|excel|powerpoint) (files?|documents?)|spreadsheets?", r"docx|xlsx|pptx|excel|spreadsheet", [
        ("openpyxl", r"openpyxl"), ("SheetJS", r"\"xlsx\"|sheetjs"), ("ExcelJS", r"exceljs"), ("python-docx", r"python-docx"),
        ("docx", r"\"docx\"|docx-rs"), ("Mammoth", r"mammoth"), ("calamine", r"calamine"), ("python-pptx", r"python-pptx|pptxgenjs"),
        ("Apache POI", r"org\.apache\.poi"), ("LibreOffice", r"libreoffice")]),
    "ebooks": ("documents", r"\bepubs?\b|e-?book reader|电子书|小说阅读", r"epub|ebook", [
        ("epub.js", r"epubjs|epub\.js"), ("EbookLib", r"ebooklib"), ("foliate-js", r"foliate"), ("Readium", r"readium"), ("epub", r"^epub(-\w+)?\s*=")]),
    "editor": ("documents", r"(rich[- ]text|markdown|wysiwyg|code) editor|所见即所得|markdown ?编辑器", r"(rich|markdown|md|code|text)[_-]?editor|tiptap|prosemirror", [
        ("Tiptap", r"@tiptap/"), ("ProseMirror", r"prosemirror"), ("Lexical", r"\"lexical\"|@lexical/"), ("CodeMirror", r"codemirror"),
        ("Monaco", r"monaco-editor|@monaco-editor"), ("Milkdown", r"@milkdown/"), ("BlockNote", r"@blocknote/"), ("Quill", r"\"quill\"|flutter_quill"), ("Slate", r"\"slate\"")]),
    "translate": ("documents", r"(live|real[- ]time|instant|offline|screen|text|document|pdf|subtitle|machine|ai|auto|automatic|bilingual|comic|manga|page|selection|voice|speech|game|local|neural) translat\w+|"
                  r"\btranslat(e|es|ing|or|ion) (app|tool|engine|extension|api|any|text|selected|subtitles|(web ?)?pages?|documents?|between|speech|manga|games?|books?)\b|\btranslators?\b|(?<!全量)(?<!中文)翻译(?!版|自|项目)|翻訳",
                  r"translat(e|or|ion)(?!s?/|s\.)", [
        ("DeepL", r"\bdeepl\b"), ("Google Translate", r"googletrans|google-translate|deep-translator"), ("Argos Translate", r"argos-?translate"),
        ("LibreTranslate", r"libretranslate"), ("ML Kit", r"mlkit[:_-](google_mlkit_)?translat"), ("Bergamot", r"bergamot"), ("NLLB", r"\bnllb\b")]),
    # ---- sound and video
    "stt": ("sound", r"speech[- ]to[- ]text|speech recognition|\btranscri(be|bes|ption|bing)\b|\bdictation\b|voice typing|\basr\b|语音识别|语音转文字|语音输入|转写|文字起こし|音声認識",
            r"whisper|transcri(be|ption|ber)|speech[_-]?(to[_-]?text|recogn)|(^|[/_-])(stt|asr)([/_.-]|$)|dictation", [
                ("Whisper", r"whisper"), ("Vosk", r"\bvosk\b"), ("SenseVoice", r"funasr|sensevoice"), ("sherpa-onnx", r"sherpa[-_]onnx"),
                ("Parakeet", r"parakeet|fluidaudio"), ("Deepgram", r"deepgram"), ("AssemblyAI", r"assemblyai"), ("Moonshine", r"moonshine"),
                ("transcribe-rs", r"transcribe-rs")]),
    "tts": ("sound", r"text[- ]to[- ]speech|\btts\b|voice cloning|read[- ]aloud|speech synthesis|语音合成|配音|声音克隆|音声合成",
            r"(^|[/_-])tts|text[_-]?to[_-]?speech|speech[_-]?synth|voice[_-]?clon", [
                ("Piper", r"piper-?tts|piper-rs|\bpiper1"), ("Kokoro", r"kokoro"), ("Edge TTS", r"edge-?tts|msedge-tts"), ("ElevenLabs", r"elevenlabs"),
                ("gTTS", r"\bgtts\b"), ("pyttsx3", r"pyttsx3"), ("Coqui", r"coqui|^\W*TTS\b(?-i:)"), ("Chatterbox", r"chatterbox"),
                ("CosyVoice", r"cosyvoice"), ("GPT-SoVITS", r"sovits"), ("F5-TTS", r"\bf5-tts"), ("Flutter TTS", r"flutter_tts")]),
    "speakers": ("sound", r"speaker (diari[sz]ation|identification|recognition)|diari[sz]\w+|who (said|spoke)|说话人(分离|识别)", r"diari[sz]|speaker[_-]?(id|embed|recog)", [
        ("pyannote", r"pyannote"), ("SpeechBrain", r"speechbrain")]),
    "clean-audio": ("sound", r"noise suppression|(audio|voice|mic\w*|speech|background) (noise|denois\w*)|(vocal|stem|source) separation|vocal remov\w+|降噪|人声分离", r"denois|noise[_-]?(suppress|reduc|cancel)|stem[_-]?sep|vocal[_-]?(sep|remov)", [
        ("Demucs", r"demucs"), ("Spleeter", r"spleeter"), ("RNNoise", r"rnnoise|nnnoiseless"), ("DeepFilterNet", r"deep-?filter"), ("audio-separator", r"audio-separator")]),
    "video": ("sound", r"video (edit\w*|convert\w*|compress\w*|trimm\w*|cut\w*)|(edit|convert|compress|trim) (your )?videos?|视频(剪辑|编辑|转换|压缩)", r"ffmpeg|video[_-]?(edit|export|encod|render|convert)", [
        ("FFmpeg", r"ffmpeg"), ("MoviePy", r"moviepy"), ("Remotion", r"\"remotion\"|@remotion/"), ("GStreamer", r"gstreamer|\bgst\b"), ("MLT", r"\bmlt-framework")]),
    "player": ("sound", r"(video|media|music|audio) player|播放器", r"(video|media|music|audio)[_-]?player|playback", [
        ("Media3", r"media3|exoplayer"), ("mpv", r"libmpv|\bmpv\b|media_kit"), ("VLC", r"libvlc|\bvlc\b"), ("hls.js", r"hls\.js"),
        ("just_audio", r"just_audio"), ("Howler", r"\"howler\""), ("Rodio", r"^rodio\s*="), ("Video.js", r"\"video\.js\"")]),
    "screen": ("sound", r"screen[- ]?(record\w*|captur\w*)|(tak\w+|captur\w+|annotat\w+|edit\w*) (a |your )?screenshots?|screenshot (tool|app|annotat\w+|captur\w+|manager|editor|utility)|录屏|截图|截屏", r"screen[_-]?(record|captur|shot(?!s\b))", [
        ("ScreenCaptureKit", r"screencapturekit"), ("xcap", r"^xcap\s*=|node-screenshots"), ("scap", r"^scap\s*="), ("windows-capture", r"windows-capture"), ("mss", r"^\W*mss\b")]),
    # ---- AI and search
    "local-ai": ("ai", r"local(ly[- ]run)? (llms?|ai models?|models)|\bollama\b|llama\.cpp|run\w* (llms|models) locally|本地(大)?模型|离线大模型", r"ollama|llama[_-]?cpp|local[_-]?(llm|model)", [
        ("Ollama", r"ollama"), ("llama.cpp", r"llama[-_.]?cpp|\bllama-rs|llama_cpp"), ("MLX", r"mlx-lm|mlx-swift|\bmlx\b"), ("vLLM", r"^\W*vllm\b"),
        ("LM Studio", r"lmstudio"), ("WebLLM", r"web-llm"), ("Transformers", r"^\W*transformers\b|@(huggingface|xenova)/transformers")]),
    "cloud-ai": ("ai", r"(openai|anthropic|gemini|chatgpt|claude) api|bring your own (api )?key|\bbyok\b", r"openai|anthropic|gemini|llm[_-]?(client|provider)", [
        ("OpenAI", r"\"openai\"|^\W*openai\b|async-openai|@ai-sdk/openai|go-openai"), ("Anthropic", r"@anthropic-ai/sdk|^\W*anthropic\b|@ai-sdk/anthropic"),
        ("Gemini", r"google-generativeai|@google/genai|google-genai|generativeai"), ("AI SDK", r"\"ai\":"), ("LiteLLM", r"litellm"), ("LangChain", r"langchain")]),
    "meaning-search": ("ai", r"semantic search|vector (search|database|store)|\brag\b|retrieval[- ]augmented|语义搜索|向量(检索|数据库)|知识库检索", r"embedding|vector[_-]?(store|db|search)|semantic[_-]?search|(^|/)rag([/_.-])", [
        ("sqlite-vec", r"sqlite-vec"), ("LanceDB", r"lancedb"), ("Chroma", r"chromadb"), ("Qdrant", r"qdrant"), ("FAISS", r"faiss"), ("pgvector", r"pgvector"),
        ("Sentence Transformers", r"sentence-transformers"), ("FastEmbed", r"fastembed"), ("USearch", r"usearch"), ("Milvus", r"milvus")]),
    "text-search": ("ai", r"full[- ]text search|全文(搜索|检索)", r"full[_-]?text|search[_-]?index|(^|[/_-])fts", [
        ("Tantivy", r"tantivy"), ("Meilisearch", r"meilisearch"), ("MiniSearch", r"minisearch"), ("Fuse.js", r"fuse\.js"), ("FlexSearch", r"flexsearch"),
        ("Typesense", r"typesense"), ("Elasticsearch", r"elasticsearch|opensearch")]),
    "browser-robot": ("ai", r"browser automation|automat\w+ (the |your )?browser|headless (browser|chrome)|浏览器自动化", r"playwright|puppeteer|browser[_-]?(auto|agent|control)", [
        ("Playwright", r"playwright"), ("Puppeteer", r"puppeteer"), ("Selenium", r"selenium"), ("browser-use", r"browser-use"), ("Stagehand", r"stagehand")]),
    "web-reading": ("ai", r"web scrap\w+|scrap(e|es|ing|er)\b|web crawl\w*|网页抓取|爬虫", r"scrap(e|er|ing)|crawl", [
        ("Beautiful Soup", r"beautifulsoup|\bbs4\b"), ("Cheerio", r"cheerio"), ("Scrapy", r"^\W*scrapy\b"), ("Crawl4AI", r"crawl4ai"), ("Firecrawl", r"firecrawl"),
        ("Readability", r"@mozilla/readability|readability-lxml"), ("Trafilatura", r"trafilatura"), ("scraper", r"^scraper\s*=")]),
    # ---- pages and data
    "charts": ("data", r"\bcharts?\b|\bgraphs\b|data visuali[sz]ation|图表|数据可视化", r"(?<!flow)(?<!org)(?<!org-)chart(?!db)", [
        ("Recharts", r"recharts"), ("Chart.js", r"chart\.js|chartjs"), ("D3", r"\"d3(-\w+)?\""), ("ECharts", r"echarts"), ("Plotly", r"plotly"),
        ("fl_chart", r"fl_chart"), ("Vico", r"patrykandpatrick\.vico|\bvico\b"), ("MPAndroidChart", r"mpandroidchart"), ("ApexCharts", r"apexcharts"),
        ("Lightweight Charts", r"lightweight-charts"), ("Matplotlib", r"matplotlib")]),
    "maps": ("data", r"interactive map|(offline|google|street|world|live) maps?\b|\bmap view\b|on (a|the) map\b|openstreetmap|地图", r"(^|[/_-])map[_-]?(view|screen)|leaflet|maplibre|mapbox", [
        ("Leaflet", r"leaflet"), ("MapLibre", r"maplibre"), ("Mapbox", r"mapbox"), ("osmdroid", r"osmdroid"), ("flutter_map", r"flutter_map"), ("Google Maps", r"google[-_]maps|maps-compose|play-services-maps")]),
    "calendar": ("data", r"\bcalendars?\b|caldav|日历|日程", r"calendar|caldav|\bics\b", [
        ("CalDAV", r"caldav|tsdav"), ("FullCalendar", r"@fullcalendar/"), ("iCalendar", r"icalendar|ical\.js|ical-generator|ical4j"), ("rrule", r"\brrule\b")]),
    "email": ("data", r"\b(imap|smtp)\b|(send|sends|sending|read|reads|receiv\w*|fetch\w*|pars\w*|manag\w*) (your )?e-?mails?\b|e-?mail (client|inbox|sync|sending|server|digest|app|marketing)|\binbox(es)?\b|邮件|邮箱",
              r"imap|smtp|mailer|(send|read|fetch|parse)[_-]?e?mail|(^|[/_-])e?mail[_-]?(send|client|service|sync|pars|provid|fetch)", [
        ("Nodemailer", r"nodemailer"), ("IMAP", r"\bimap\w*\b"), ("MailKit", r"mailkit"), ("Jakarta Mail", r"jakarta\.mail|javax\.mail"), ("Lettre", r"^lettre\s*="), ("Resend", r"\"resend\"")]),
    "three-d": ("data", r"\b3d (models?|viewer|scan\w*|print\w*|model+ing|graphics|engine)|\bcad\b|3d ?(模型|建模|打印)", r"(^|[/_-])(3d|mesh|gltf|stl)([/_.-])|three[_-]?(scene|viewer)", [
        ("Three.js", r"\"three\"|@react-three/"), ("Babylon.js", r"@babylonjs/|babylonjs"), ("OpenCASCADE", r"opencascade|cadquery|build123d|\bocct"), ("Open3D", r"open3d"), ("trimesh", r"trimesh")]),
    "games": ("data", r"game engine|made with (godot|unity)|游戏引擎", r"(^|/)project\.godot$", [
        ("Bevy", r"^bevy\s*="), ("Phaser", r"\"phaser\""), ("PixiJS", r"pixi\.js|\"pixi"), ("Pygame", r"pygame"), ("Macroquad", r"macroquad"), ("LibGDX", r"badlogicgames"), ("raylib", r"raylib"), ("Flame", r"^\s+flame:")]),
    "bank": ("data", r"bank (sync|import|connection|statement)s?|\bplaid\b|open banking|账单导入", r"plaid|gocardless|simplefin|bank[_-]?(sync|import|statement)", [
        ("Plaid", r"\bplaid\b"), ("GoCardless", r"gocardless|nordigen"), ("OFX", r"ofxparse|ofxtools|\bofx-?(parser|js|data|go)\b"), ("SimpleFIN", r"simplefin")]),
    "payments": ("data", r"accept payments|online payments|stripe|支付(接入|集成)", r"stripe|payment|checkout", [
        ("Stripe", r"stripe"), ("PayPal", r"paypal"), ("RevenueCat", r"revenuecat|purchases_flutter"), ("Lemon Squeezy", r"lemonsqueezy"), ("Polar", r"@polar-sh/")]),
    # ---- devices and connections
    "login": ("devices", r"\b(oauth2?|sso|single sign-on|passkeys?|two-factor|2fa|totp)\b|单点登录", r"(^|/)auth([/_.-]|$)|oauth|passkey|totp", [
        ("Better Auth", r"better-auth"), ("Auth.js", r"next-auth|@auth/core"), ("Passport", r"\"passport"), ("Clerk", r"@clerk/"), ("Firebase Auth", r"firebase[-_]auth"),
        ("Authlib", r"authlib"), ("TOTP", r"pyotp|otplib|\btotp"), ("WebAuthn", r"webauthn")]),
    "encryption": ("devices", r"end[- ]to[- ]end encrypt\w*|\be2ee\b|zero[- ]knowledge|encrypted (storage|vault|backups?)|端到端加密", r"crypto|encrypt|cipher", [
        ("libsodium", r"sodium"), ("SQLCipher", r"sqlcipher"), ("age", r"^age\s*=|filippo\.io/age"), ("TweetNaCl", r"tweetnacl|pynacl"), ("OpenPGP", r"openpgp"), ("Argon2", r"argon2")]),
    "sync": ("devices", r"sync\w* (across|between) (your |all )?devices|\bcrdt\b|real[- ]time collaboration|多端同步|云同步|webdav", r"(^|[/_-])(sync|webdav|crdt)([/_.-]|$)", [
        ("Yjs", r"\"yjs\"|^yrs\s*="), ("Automerge", r"automerge"), ("Loro", r"\bloro\b"), ("PowerSync", r"powersync"), ("WebDAV", r"webdav"), ("Rclone", r"rclone"), ("CloudKit", r"cloudkit")]),
    "calls": ("devices", r"\bwebrtc\b|video (calls?|conferenc\w+)|screen sharing|remote desktop|视频通话|远程桌面|屏幕共享", r"webrtc|peer[_-]?connection|livekit", [
        ("WebRTC", r"webrtc|aiortc|\"peerjs\""), ("LiveKit", r"livekit"), ("mediasoup", r"mediasoup"), ("iroh", r"^iroh\s*=")]),
    "alerts": ("devices", r"push notifications?|推送通知", r"(push[_-]?)?notif(y|ication)", [
        ("Firebase", r"firebase[-_]messaging"), ("Web Push", r"web-?push"), ("Apprise", r"apprise"), ("ntfy", r"\bntfy"), ("Flutter", r"flutter_local_notifications"), ("Notifee", r"notifee")]),
    "bluetooth": ("devices", r"\bbluetooth\b|\bble\b|蓝牙", r"bluetooth|(^|[/_-])ble([/_.-])", [
        ("Bleak", r"\bbleak\b"), ("btleplug", r"btleplug"), ("Flutter Blue", r"flutter_blue|flutter_reactive_ble"), ("BLE", r"react-native-ble|\bnoble\b")]),
    "smart-home": ("devices", r"\bmqtt\b|\bzigbee\b|home assistant|homeassistant|智能家居", r"mqtt|zigbee|(^|/)custom_components/", [
        ("MQTT", r"mqtt"), ("Matter", r"matter\.js|@project-chip|chip-core"), ("Home Assistant", r"\"homeassistant\"|^\W*homeassistant\b|hass-"), ("ESPHome", r"esphome")]),
    "terminal": ("devices", r"\bssh\b|\bsftp\b|terminal emulator|终端模拟", r"(^|[/_-])(ssh|sftp|pty|xterm)([/_.-]|$)", [
        ("xterm.js", r"@xterm/|\"xterm\""), ("node-pty", r"node-pty"), ("portable-pty", r"portable-pty"), ("ssh2", r"\"ssh2\"|^ssh2\s*="), ("russh", r"\brussh"), ("Paramiko", r"paramiko|asyncssh")]),
    "health-data": ("devices", r"health connect|healthkit|apple health|\bgarmin\b|\bstrava\b|\bfitbit\b|健康数据", r"health[_-]?(connect|kit)|garmin|strava|\bfit[_-]?(parser|file)", [
        ("Health Connect", r"androidx\.health|health[-_]connect"), ("Garmin", r"garminconnect|garth"), ("FIT", r"fitparse|fit-tool|fitdecode|fit-file-parser"), ("Strava", r"strava")]),
}
# The texts are searched in lower case: many times faster than ignoring the case.
TOOLS = {tool: {"theme": theme, "says": re.compile(says), "path": re.compile(path, re.M),
                "libs": [(name, re.compile(p, re.I | re.M)) for name, p in libs]}
         for tool, (theme, says, path, libs) in TOOLS.items()}

# What the tool is used for: words near the place where it is mentioned.
PURPOSES = {
    "documents": r"\bdocuments?\b|\bscann?(ed|er|s)?\b|\bpdfs?\b|文档|扫描件",
    "books": r"\b(books?|ebooks?|novels?|audiobooks?)\b|书籍|图书|小说|有声书",
    "invoices": r"\b(invoices?|receipts?|bills?|expenses?|bank statements?)\b|发票|票据|小票|账单|レシート",
    "handwriting": r"handwrit\w*|手写",
    "screen": r"\bscreen(shots?)?\b|\bclipboard\b|\boverlay\b|截图|屏幕|截屏",
    "comics": r"\b(manga|comics?|webtoons?)\b|漫画",
    "formulas": r"\b(formulas?|equations?|latex)\b|公式",
    "tables": r"\btables?\b|表格",
    "cards": r"\b(id cards?|passports?|business cards?|driver'?s licen[cs]es?)\b|身份证|名片",
    "plates": r"licen[cs]e plates?|number plates?|\b(alpr|anpr)\b|车牌",
    "subtitles": r"\b(subtitles?|captions?|srt)\b|字幕",
    "labels": r"\b(labels?|nutrition|medicines?|prescriptions?|ingredients?|packag\w+)\b|配料|药品",
    "people": r"\b(persons?|people|pedestrians?|humans?)\b|行人|人员",
    "vehicles": r"\b(cars?|vehicles?|traffic|drones?|parking)\b|车辆|交通",
    "animals": r"\b(animals?|birds?|pets?|cats?|dogs?|wildlife|livestock)\b|动物|宠物",
    "food": r"\b(food|meals?|dish(es)?|fruits?|calories)\b|食物|菜品",
    "plants": r"\b(plants?|crops?|leaf|leaves|trees?|farm\w*)\b|植物|农作物",
    "products": r"\b(products?|retail|inventory|warehouse|defects?)\b|商品|缺陷|仓库",
    "cameras": r"\b(cameras?|cctv|surveillance|rtsp)\b|摄像头|监控",
    "game-screens": r"\bgames?\b|游戏",
    "medical": r"\b(medical|x-?rays?|clinical|tumou?rs?)\b|医学|医疗",
    "dictation": r"\b(dictat\w+|voice typing|typing|push[- ]to[- ]talk|hotkey)\b|语音输入|输入法",
    "meetings": r"\b(meetings?|calls?|interviews?)\b|会议|访谈",
    "voice-notes": r"\b(voice (notes?|memos?)|journal\w*|diary)\b|录音笔记|日记",
    "lectures": r"\b(lectures?|podcasts?|courses?)\b|播客|课程|讲座",
    "commands": r"\b(voice (commands?|assistants?|agents?|control)|wake word)\b|语音助手|语音控制",
    "videos": r"\b(videos?|dub(bing|bed)?|narrat\w+|movies?)\b|视频|配音",
    "websites": r"\b(web ?pages?|websites?|browsers?|articles?)\b|网页",
    "chats": r"\b(chats?|messages?|conversations?)\b|聊天",
}
PURPOSES = {name: rx(p) for name, p in PURPOSES.items()}
USED_FOR = {
    "ocr": ["documents", "books", "invoices", "handwriting", "screen", "comics", "formulas", "tables", "cards", "plates", "subtitles", "labels", "medical"],
    "objects": ["people", "vehicles", "animals", "food", "plants", "products", "cameras", "game-screens", "screen", "medical"],
    "stt": ["dictation", "meetings", "subtitles", "voice-notes", "lectures", "commands", "videos"],
    "tts": ["books", "videos", "commands", "websites", "chats"],
    "translate": ["documents", "books", "screen", "comics", "subtitles", "websites", "chats", "game-screens"],
}

# Tools that work with words, so the language matters. The coverage below comes
# from each engine's own documentation (checked December 2026).
SPEAKS = {
    "ocr": {
        "Tesseract": ALL, "EasyOCR": ALL, "PaddleOCR": [x for x in ALL], "RapidOCR": ALL, "ML Kit": LATIN,
        "Surya": ALL, "OCRmyPDF": ALL, "Manga OCR": ["ja"],
    },
    "stt": {
        "Whisper": ALL, "Vosk": [x for x in ALL if x != "ro"], "SenseVoice": ["zh", "en", "ja"],
        "Parakeet": [x for x in ALL if x not in ("tr", "zh", "ja")],
    },
    "tts": {
        "Piper": ALL, "Edge TTS": ALL, "gTTS": ALL, "Kokoro": ["en", "es", "fr", "it", "pt", "zh", "ja"],
    },
    "translate": {"DeepL": ALL, "Google Translate": ALL, "ML Kit": ALL},
}
# These read the reader's language only after it is chosen in the settings.
NEEDS_CHOICE = {"Tesseract", "EasyOCR", "PaddleOCR", "RapidOCR", "Piper", "Edge TTS", "gTTS", "Vosk"}
MANY = rx(r"\b\d{2,3}\+? ?(?:different )?languages|multi-?lingual|多语言|多语种|\d{2,3} ?[多余+]* ?种语言|any language|多言語")
# Set up for one language in the code itself / only described so by the author.
ONLY = {
    "zh": (rx(r"chi_sim|chi_tra|chinesetextrecogni|text-recognition-chinese"), rx(r"chinese (ocr|characters?|text)|中文(ocr|识别|文字)|汉字")),
    "ja": (rx(r"\bjpn\b|japanesetextrecogni|text-recognition-japanese"), rx(r"japanese (ocr|text|speech)|manga[- ]?ocr|manga translat")),
}
# Signs in the code that languages with Latin letters are covered as well.
LATIN_TOO = rx(r"\b(ron|deu|fra|spa|ita|por|pol|tur|rus)\b|(?<!chinese)(?<!japanese)(?<!korean)(?<!devanagari)textrecognizeroptions|text-recognition[\"':]")

CODE = rx(r"\.(py|[jt]sx?|mjs|rs|go|java|kts?|swift|cs|cpp|cc|c|hpp?|dart|rb|php|vue|svelte|ahk|ps1|lua|zig|mm?)$")
NOT_OWN_CODE = rx(r"(^|/)(tests?|__tests__|specs?|mocks?|fixtures|node_modules|vendor|third_?party|external|dist|build|docs?|examples?|samples?|"
                  r"e2e|demos?|[\w.]*tests|i18n|locales?|lang|translations?|\.\w[^/]*|benchmarks?|bench|scripts|migrations|generated|storybook)/|[._-](test|spec|stories|d)\.\w+$|(^|/)(test_|__init__\.py$|benchmark)|_test\.\w+$|\.config\.\w+$|\.unit\.\w+$|(?-i:Tests?\.(cs|swift|kt|java)$)")
MANIFEST = rx(r"(^|/)(package\.json|requirements[\w.-]*\.txt|pyproject\.toml|setup\.py|pipfile|environment\.ya?ml|cargo\.toml|go\.mod|"
              r"build\.gradle(\.kts)?|libs\.versions\.toml|pubspec\.yaml|package\.swift|podfile|[\w.-]+\.csproj|directory\.packages\.props|"
              r"composer\.json|gemfile|vcpkg\.json|cmakelists\.txt|dockerfile|manifest\.json|project\.yml)$")


def own_code(paths):
    # A file name may even contain a line break; places() works line by line.
    return [p for p in paths if CODE.search(p) and not NOT_OWN_CODE.search(p) and "\n" not in p]


def places(tool, paths, most=4, joined=None):
    """Files that hold the tool, the most telling first. `joined` is all the
    paths in lower case, one on each line, when the caller already has it."""
    pattern = TOOLS[tool]["path"]
    if joined is None:
        joined = "\n".join(paths).lower()
    lines = {}                                   # line number: path
    line = last = 0
    for m in pattern.finditer(joined):
        line += joined.count("\n", last, m.end())
        last = m.end()
        lines[line] = paths[line]
    found = list(lines.values())
    named = [p for p in found if pattern.search(p.rsplit("/", 1)[-1].lower())]
    return sorted(named or found, key=lambda p: (p.count("/"), len(p)))[:most]


def dependencies(manifests):
    """Text to search for libraries, and the same without development-only ones."""
    everything, shipped = [], []
    for path, text in manifests.items():
        if path.lower().endswith("package.json"):
            try:
                data = json.loads(text)
            except ValueError:
                continue
            if not isinstance(data, dict):
                continue
            def lines(*keys):
                groups = [data.get(k) for k in keys]
                return "\n".join(f'"{name}":' for g in groups if isinstance(g, dict) for name in g)
            shipped.append(lines("dependencies", "optionalDependencies"))
            everything.append(lines("dependencies", "optionalDependencies", "devDependencies"))
        else:
            text = re.sub(r"(?m)^\s*(#|//).*$|^\s*(name|description|keywords|authors|repository|homepage)\s*=.*$", "", text)
            shipped.append(text)
            everything.append(text)
    return "\n".join(everything), "\n".join(shipped)


def around(pattern, text, reach=110, most=14):
    parts = []
    for i, m in enumerate(pattern.finditer(text)):
        if i == most:
            break
        parts.append(text[max(0, m.start() - reach):m.end() + reach])
    return "\n".join(parts)


SPECIAL = {"ocr", "objects", "faces", "cutout", "upscale", "stt", "tts", "speakers", "clean-audio", "bank"}

# Library names that are also ordinary words: only the dependency files count.
ORDINARY_WORDS = {"Sharp", "Matter", "Marker", "scraper", "Polar", "Slate", "Quill", "Passport", "Flutter", "Readability",
                  "Resend", "Supervision", "docx", "epub", "Transformers", "Flame", "Piper", "Moonshine", "Howler", "Phaser"}

NEGATED = rx(r"(\bno|\bnot|without|不做|无需|不需要|不用)\s*$")


def says(pattern, text):
    """How many times the text names the tool, not counting 'no OCR needed'."""
    return sum(1 for m in pattern.finditer(text) if not NEGATED.search(text[max(0, m.start() - 12):m.start()]))


def languages(tool, engines, near, code, project_language):
    """Languages the tool can handle in this project: a list, or None if unknown."""
    known = [set(SPEAKS[tool][e]) for e in engines if e in SPEAKS[tool]]
    cover = set().union(*known) if known else None
    many = bool(MANY.search(near))
    evidence = near + "\n" + code
    if not many:
        if engines == ["Manga OCR"]:
            return ["ja"]
        for language, (in_code, in_words) in ONLY.items():
            if tool != "translate" and not LATIN_TOO.search(code) and (
                    in_code.search(code) or in_words.search(near) and (not cover or project_language == language)):
                return ["en", language]
        if project_language in ("zh", "ja", "ko", "ru"):
            # The engine may know more, but the app was set up for its own
            # language, unless the engine picks the language by itself.
            by_itself = cover if cover and any(e not in NEEDS_CHOICE and len(SPEAKS[tool].get(e, [])) > 6 for e in engines) else None
            if not by_itself and re.search(r"pp-?ocr_?v6", evidence, re.I):
                by_itself = set(LATIN) | {"zh", "ja"}      # one model for 50 languages
            return sorted(by_itself or {"en", project_language})
    if cover:
        return sorted(cover)
    return sorted(ALL) if many else None


def find_tools(project, scan, project_language):
    """[{id, uses, for, langs, files}] for one project. `scan` comes from scan.py."""
    readme = re.sub(r"<[^>]+>|\]\([^)]*\)|https?://\S+", " ", scan.get("readme", ""))
    intro = project["description"] + "\n" + " ".join(t.replace("-", " ") for t in project["topics"]) + "\n" + project["repo"].split("/")[1].replace("-", " ")
    # The label "yolo" means the detection model, except on tools for coding agents.
    if "yolo" in project["topics"] and not re.search(r"agent|claude|codex|sandbox|cli\b", " ".join(project["topics"])):
        intro += " object detection"
    everything, shipped = dependencies(scan.get("manifests", {}))
    paths = own_code(scan.get("paths", []))
    joined = "\n".join(paths).lower()
    low_intro, low_readme = intro.lower(), readme.lower()
    code = "\n".join(scan.get("code", {}).values())
    kit = "\n".join(re.findall(r"text-recognition[\w-]*[\"':]", everything))     # which ML Kit alphabets
    found = []
    for tool, t in TOOLS.items():
        depends = shipped if tool in ("browser-robot", "web-reading") else everything
        engines = [name for name, p in t["libs"] if p.search(depends)]
        in_intro, in_readme = says(t["says"], low_intro), says(t["says"], low_readme)
        files = places(tool, paths, joined=joined)
        if not (engines or in_intro or (in_readme >= 2 and files)):
            continue
        near = around(t["says"], low_intro + "\n" + low_readme)
        if in_readme or in_intro or files:
            engines += [name for name, p in t["libs"] if name not in engines and len(name) > 3 and name not in ORDINARY_WORDS and
                        re.search(rf"(?<![\w-]){re.escape(name.lower())}(?![\w-])", near)]
        # A general library (say, for resizing pictures) that nobody mentions and
        # that has no file of its own is not something worth taking.
        if not (in_intro or in_readme or files or tool in SPECIAL):
            continue
        entry = {"id": tool}
        if in_intro:
            entry["main"] = True          # the project is about this
        if engines:
            entry["uses"] = engines[:4]
        if tool in USED_FOR:
            # The project's own subject counts too: a receipt app's OCR reads receipts.
            text = near + "\n" + project["description"]
            hits = {p: len(PURPOSES[p].findall(text)) + 3 * bool(PURPOSES[p].search(intro)) for p in USED_FOR[tool]}
            best = [p for p, n in sorted(hits.items(), key=lambda x: -x[1]) if n >= 2][:4]
            if best:
                entry["for"] = best
        if tool in SPEAKS:
            langs = languages(tool, engines, near, code + "\n" + kit if tool == "ocr" else code, project_language)
            if langs is not None:
                entry["langs"] = "all" if set(langs) == set(ALL) else langs
                if set(engines) & NEEDS_CHOICE:
                    entry["choose"] = True
        if files:
            entry["files"] = files
        found.append(entry)
    return found
