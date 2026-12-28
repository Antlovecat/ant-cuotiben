package com.cuotistudio.app

import android.Manifest
import android.graphics.Bitmap
import android.graphics.Rect
import android.graphics.RectF
import android.net.Uri
import android.os.Bundle
import android.os.Environment
import android.provider.MediaStore
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.border
import androidx.compose.foundation.clickable
import androidx.compose.foundation.gestures.detectDragGestures
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.drawscope.scale as dsScale
import androidx.compose.ui.input.pointer.pointerInput
import androidx.compose.ui.layout.ContentScale
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.platform.LocalLifecycleOwner
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.FileProvider
import com.cuotistudio.app.data.DbHelper
import com.cuotistudio.app.data.Notebook
import com.cuotistudio.app.data.Question
import com.cuotistudio.app.image.ImageProcessor
import com.cuotistudio.app.ocr.PpOcrEngine
import com.cuotistudio.app.print.PrintPdf
import com.cuotistudio.app.search.QuestionSearch
import com.cuotistudio.app.search.SearchCandidate
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.io.File
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.concurrent.Executors
import kotlin.math.max
import kotlin.math.min
import kotlin.math.roundToInt

class MainActivity : ComponentActivity() {
    private lateinit var db: DbHelper
    private lateinit var ocr: PpOcrEngine

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        db = DbHelper(this)
        ocr = PpOcrEngine(this)
        setContent {
            MaterialTheme(colorScheme = lightColorScheme(
                primary = Color(0xFF2B5FD9),
                secondaryContainer = Color(0xFFE3ECFF),
                surface = Color(0xFFF7F9FC)
            )) {
                MainScreen(db, ocr)
            }
        }
    }

    override fun onDestroy() {
        ocr.close()
        super.onDestroy()
    }
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun MainScreen(db: DbHelper, ocr: PpOcrEngine) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    val exec = remember { Executors.newSingleThreadExecutor() }
    val hwRemover = remember { com.cuotistudio.app.image.HandwritingRemover(context) }

    var tab by remember { mutableIntStateOf(0) }
    var status by remember { mutableStateOf("就绪 · 正在加载离线 OCR…") }
    var photo by remember { mutableStateOf<Bitmap?>(null) }
    var regions by remember { mutableStateOf<List<PpOcrEngine.QRegion>>(emptyList()) }
    var pending by remember { mutableStateOf<List<Question>>(emptyList()) }
    var selectedRegions by remember { mutableStateOf<Set<Int>>(emptySet()) }
    var boxes by remember { mutableStateOf<List<Rect>>(emptyList()) }
    var manualMode by remember { mutableStateOf(false) }
    var draft by remember { mutableStateOf<Rect?>(null) }
    var notebooks by remember { mutableStateOf(db.listNotebooks()) }
    var currentNb by remember { mutableStateOf<Notebook?>(null) }
    var questions by remember { mutableStateOf<List<Question>>(emptyList()) }
    var printSource by remember { mutableIntStateOf(0) } // 0=错题本 1=刚识别
    var printColumns by remember { mutableIntStateOf(2) }
    var printSelection by remember { mutableStateOf<Set<String>>(emptySet()) }
    var nbDialog by remember { mutableStateOf(false) }
    var newNbName by remember { mutableStateOf("") }
    var newNbSubject by remember { mutableStateOf("数学") }
    var editQuestion by remember { mutableStateOf<Question?>(null) }
    var searchTarget by remember { mutableStateOf<Question?>(null) }
    var candidates by remember { mutableStateOf<List<SearchCandidate>>(emptyList()) }
    var searching by remember { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        val ocrMsg = withContext(Dispatchers.IO) { ocr.init() }
        val hwMsg = withContext(Dispatchers.IO) { hwRemover.init() }
        status = "$ocrMsg · $hwMsg"
        if (notebooks.isEmpty()) {
            withContext(Dispatchers.IO) { db.createNotebook("默认错题本", "数学") }
            notebooks = db.listNotebooks()
        }
        currentNb = notebooks.firstOrNull()
        questions = currentNb?.let { withContext(Dispatchers.IO) { db.listQuestions(it.id) } } ?: emptyList()
    }

    fun refreshNotebooks() {
        notebooks = db.listNotebooks()
        if (currentNb == null || notebooks.none { it.id == currentNb?.id }) currentNb = notebooks.firstOrNull()
        questions = currentNb?.let { db.listQuestions(it.id) } ?: emptyList()
    }

    val cameraPermission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) { granted ->
        status = if (granted) "相机已授权" else "相机未授权，可使用相册导入"
    }
    LaunchedEffect(Unit) { cameraPermission.launch(Manifest.permission.CAMERA) }

    // 拍照后临时文件
    var cameraCapture by remember { mutableStateOf<ImageCapture?>(null) }
    val tempPhotoFile = remember {
        File(context.getExternalFilesDir(Environment.DIRECTORY_PICTURES), "capture.jpg").apply { parentFile?.mkdirs() }
    }
    val takePictureLauncher = rememberLauncherForActivityResult(ActivityResultContracts.TakePicture()) { ok ->
        if (ok && tempPhotoFile.exists()) {
            val bmp = BitmapFactoryCompat.decode(tempPhotoFile.absolutePath, 1600) ?: return@rememberLauncherForActivityResult
            photo = bmp
            scope.launch { processPhoto(bmp, ocr, hwRemover, onStatus = { status = it }, onDone = { r -> regions = r }) }
        }
    }
    val pickImageLauncher = rememberLauncherForActivityResult(ActivityResultContracts.GetContent()) { uri: Uri? ->
        if (uri != null) {
            scope.launch {
                status = "正在读取相册图片…"
                val bmp = withContext(Dispatchers.IO) { loadUri(context, uri) }
                if (bmp != null) {
                    photo = bmp
                    processPhoto(bmp, ocr, hwRemover, onStatus = { status = it }, onDone = { r -> regions = r })
                } else status = "图片读取失败"
            }
        }
    }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("错题工坊", fontWeight = FontWeight.Bold) },
                actions = {
                    Text(status, fontSize = 11.sp, color = Color.Gray,
                        modifier = Modifier.padding(end = 12.dp).widthIn(max = 180.dp))
                }
            )
        },
        bottomBar = {
            NavigationBar {
                NavigationBarItem(tab == 0, onClick = { tab = 0 },
                    icon = { Icon(Icons.Default.Home, null) }, label = { Text("拍照识别") })
                NavigationBarItem(tab == 1, onClick = { tab = 1 },
                    icon = { Icon(Icons.Default.List, null) }, label = { Text("错题本") })
                NavigationBarItem(tab == 2, onClick = { tab = 2 },
                    icon = { Icon(Icons.Default.Share, null) }, label = { Text("打印版") })
            }
        }
    ) { pad ->
        when (tab) {
            0 -> CaptureTab(
                modifier = Modifier.padding(pad),
                photo = photo, regions = regions, boxes = boxes, draft = draft,
                manualMode = manualMode, selected = selectedRegions,
                cameraCapture = cameraCapture,
                onCameraReady = { cameraCapture = it },
                onTakePhoto = {
                    val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", tempPhotoFile)
                    takePictureLauncher.launch(uri)
                },
                onPick = { pickImageLauncher.launch("image/*") },
                onToggleManual = { manualMode = !manualMode },
                onBoxes = { boxes = it },
                onDraft = { draft = it },
                onAutoSplit = {
                    val b = photo ?: return@CaptureTab
                    scope.launch { processPhoto(b, ocr, hwRemover, onStatus = { status = it }, onDone = { r -> regions = r }) }
                },
                onStitch = {
                    val b = photo ?: return@CaptureTab
                    if (boxes.isEmpty()) return@CaptureTab
                    scope.launch {
                        status = "正在拼合 ${boxes.size} 段跨列/跨页内容…"
                        val stitched = withContext(Dispatchers.Default) { ImageProcessor.stitch(boxes.map { ImageProcessor.crop(b, it) }) }
                        val lines = withContext(Dispatchers.Default) { ocr.recognize(stitched) }
                        val nbId = currentNb?.id ?: notebooks.first().id
                        val q = Question(
                            id = java.util.UUID.randomUUID().toString().take(12), notebookId = nbId,
                            number = "拼合", text = lines.joinToString("\n") { it.text },
                            latex = lines.map { ocr.normalizeLatex(it.text) }.filter { it.startsWith("$$") }.joinToString("\n"),
                            imagePath = db.saveImage(stitched, "q_" + System.currentTimeMillis()),
                            source = "手动框选拼合", blankLines = 2,
                            createdAt = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.CHINA).format(Date())
                        )
                        withContext(Dispatchers.IO) { db.addQuestion(q) }
                        pending = pending + q
                        questions = db.listQuestions(nbId)
                        status = "已拼合并加入错题本：${q.number}"
                    }
                },
                onSelectionChange = { selectedRegions = it },
                onSaveSelected = {
                    val b = photo ?: return@CaptureTab
                    val idxs = selectedRegions.ifEmpty { regions.indices.toSet() }
                    scope.launch {
                        val nbId = currentNb?.id ?: notebooks.first().id
                        var saved = 0
                        for (i in idxs) {
                            if (i >= regions.size) continue
                            val r = regions[i]
                            val crop = ImageProcessor.cleanPage(ImageProcessor.crop(b, r.rect)).first
                            val q = Question(
                                id = java.util.UUID.randomUUID().toString().take(12), notebookId = nbId,
                                number = r.number.ifBlank { "${i + 1}" }, text = r.text,
                                latex = r.formulas.joinToString("\n") { ocr.normalizeLatex(it) },
                                imagePath = db.saveImage(crop, "q_${System.currentTimeMillis()}_$i"),
                                source = "拍照识别", blankLines = 2,
                                createdAt = SimpleDateFormat("yyyy-MM-dd HH:mm:ss", Locale.CHINA).format(Date())
                            )
                            withContext(Dispatchers.IO) { db.addQuestion(q) }
                            pending = pending + q
                            saved++
                        }
                        questions = db.listQuestions(nbId)
                        status = "已保存 $saved 题到「${notebooks.first { it.id == nbId }.name}」"
                        selectedRegions = emptySet()
                    }
                }
            )
            1 -> NotebookTab(
                modifier = Modifier.padding(pad),
                notebooks = notebooks, currentNb = currentNb, questions = questions,
                onSelectNb = { currentNb = it; questions = db.listQuestions(it.id) },
                onCreateNb = { nbDialog = true },
                onDeleteNb = { nb ->
                    db.deleteNotebook(nb.id); currentNb = null; refreshNotebooks()
                },
                onDeleteQuestion = { q ->
                    db.deleteQuestion(q.id); questions = db.listQuestions(q.notebookId)
                },
                onEditQuestion = { editQuestion = it },
                onSearchPrototype = { q ->
                    searchTarget = q; candidates = emptyList(); searching = true
                    scope.launch {
                        val key = q.text.replace(Regex("""\s+"""), " ").take(80).ifBlank { q.number }
                        val res = withContext(Dispatchers.IO) { QuestionSearch.search(key) }
                        candidates = res; searching = false
                        status = "搜到 ${res.size} 张候选原题配图（按清晰度排序）"
                    }
                }
            )
            2 -> PrintTab(
                modifier = Modifier.padding(pad),
                notebooks = notebooks, currentNb = currentNb,
                questions = if (printSource == 0) questions else pending,
                selection = printSelection, onSelection = { printSelection = it },
                columns = printColumns, onColumns = { printColumns = it },
                source = printSource, onSource = { printSource = it; printSelection = emptySet() },
                onGenerate = {
                    val pool = if (printSource == 0) questions else pending
                    val picked = pool.filter { printSelection.isEmpty() || it.id in printSelection }
                    if (picked.isEmpty()) { status = "请先勾选要打印的题目"; return@PrintTab }
                    scope.launch {
                        status = "正在生成 ${if (printColumns == 1) "一页一列" else "一页两列"} PDF…"
                        val f = File(context.getExternalFilesDir(Environment.DIRECTORY_DOCUMENTS),
                            "错题打印版_${SimpleDateFormat("yyyyMMdd_HHmm", Locale.CHINA).format(Date())}_${printColumns}列.pdf")
                            .apply { parentFile?.mkdirs() }
                        withContext(Dispatchers.IO) {
                            PrintPdf.build(picked.sortedBy { it.number }, printColumns,
                                "共 ${picked.size} 题 · 一页${if (printColumns == 1) 1 else 2}列", f)
                        }
                        val uri = FileProvider.getUriForFile(context, "${context.packageName}.fileprovider", f)
                        val intent = android.content.Intent(android.content.Intent.ACTION_VIEW).apply {
                            setDataAndType(uri, "application/pdf")
                            addFlags(android.content.Intent.FLAG_GRANT_READ_URI_PERMISSION)
                        }
                        context.startActivity(android.content.Intent.createChooser(intent, "打开或打印 PDF"))
                        status = "已生成：${f.name}"
                    }
                }
            )
        }
    }

    if (nbDialog) {
        AlertDialog(
            onDismissRequest = { nbDialog = false },
            title = { Text("新建错题本") },
            text = {
                Column {
                    OutlinedTextField(newNbName, { newNbName = it }, label = { Text("名称") }, singleLine = true)
                    Spacer(Modifier.height(8.dp))
                    OutlinedTextField(newNbSubject, { newNbSubject = it }, label = { Text("科目") }, singleLine = true)
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    if (newNbName.isNotBlank()) {
                        val nb = db.createNotebook(newNbName.trim(), newNbSubject.trim())
                        currentNb = nb; newNbName = ""; refreshNotebooks()
                    }
                    nbDialog = false
                }) { Text("创建") }
            },
            dismissButton = { TextButton(onClick = { nbDialog = false }) { Text("取消") } }
        )
    }

    editQuestion?.let { q ->
        var num by remember(q.id) { mutableStateOf(q.number) }
        var txt by remember(q.id) { mutableStateOf(q.text) }
        var latex by remember(q.id) { mutableStateOf(q.latex) }
        AlertDialog(
            onDismissRequest = { editQuestion = null },
            title = { Text("编辑题目与公式") },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    OutlinedTextField(num, { num = it }, label = { Text("题号") }, singleLine = true)
                    Spacer(Modifier.height(6.dp))
                    OutlinedTextField(txt, { txt = it }, label = { Text("题干文字") }, minLines = 3)
                    Spacer(Modifier.height(6.dp))
                    OutlinedTextField(latex, { latex = it }, label = { Text("公式（LaTeX）") }, minLines = 2)
                }
            },
            confirmButton = {
                TextButton(onClick = {
                    db.updateQuestion(q.id, num, txt, latex)
                    questions = db.listQuestions(q.notebookId)
                    editQuestion = null
                }) { Text("保存") }
            },
            dismissButton = { TextButton(onClick = { editQuestion = null }) { Text("取消") } }
        )
    }

    searchTarget?.let { q ->
        AlertDialog(
            onDismissRequest = { searchTarget = null },
            title = { Text("全网原题配图 · 按清晰度筛选") },
            text = {
                Column(Modifier.verticalScroll(rememberScrollState())) {
                    Text("检索：${q.text.take(50)}", fontSize = 12.sp, color = Color.Gray)
                    Spacer(Modifier.height(8.dp))
                    if (searching) CircularProgressIndicator(Modifier.size(24.dp))
                    if (!searching && candidates.isEmpty()) Text("未找到候选图片，请检查网络或更换题干关键词。", fontSize = 13.sp)
                    candidates.forEach { c ->
                        Row(
                            modifier = Modifier.fillMaxWidth().padding(vertical = 4.dp)
                                .clip(RoundedCornerShape(8.dp)).border(1.dp, Color.LightGray)
                                .clickable {
                                    val saved = db.saveImage(c.bitmap, "proto_${System.currentTimeMillis()}")
                                    db.updateQuestionImage(q.id, saved)
                                    questions = db.listQuestions(q.notebookId)
                                    searchTarget = null
                                    status = "已替换为清晰度 ${String.format("%.0f", c.clarity)} 的原题配图"
                                }.padding(8.dp),
                            verticalAlignment = Alignment.CenterVertically
                        ) {
                            Image(c.bitmap.asImageBitmap(), null,
                                Modifier.size(76.dp, 54.dp).clip(RoundedCornerShape(4.dp)), contentScale = ContentScale.Crop)
                            Spacer(Modifier.width(10.dp))
                            Column {
                                Text("清晰度 ${String.format("%.0f", c.clarity)}", fontSize = 13.sp, fontWeight = FontWeight.Bold)
                                Text(c.url.take(60), fontSize = 10.sp, color = Color.Gray, maxLines = 2)
                            }
                        }
                    }
                }
            },
            confirmButton = { TextButton(onClick = { searchTarget = null }) { Text("关闭") } }
        )
    }
}

private suspend fun processPhoto(
    src: Bitmap,
    ocr: PpOcrEngine,
    hwRemover: com.cuotistudio.app.image.HandwritingRemover,
    onStatus: (String) -> Unit,
    onDone: (List<PpOcrEngine.QRegion>) -> Unit
) = withContext(Dispatchers.Default) {
    onStatus("AI 去手写与页面漂白…")
    val aiMask = hwRemover.predictMask(src)
    val (clean, erased) = ImageProcessor.cleanPage(src, aiMask)
    onStatus("自动纠正文字正立（擦除 $erased 像素）…")
    val q1 = ImageProcessor.quarterTurns(clean)
    val rot = ImageProcessor.rotate90(clean, q1)
    val lines1 = ocr.recognize(rot)
    val upside = ImageProcessor.upsideDownTurns(rot, lines1)
    val upright = if (upside == 2) ImageProcessor.rotate90(rot, 2) else rot
    val lines = if (upside == 2) ocr.recognize(upright) else lines1
    onStatus("纠偏与清晰化…")
    val skew = ImageProcessor.estimateSkew(upright)
    val deskew = ImageProcessor.rotateDegrees(upright, -skew)
    val enhanced = deskew
    onStatus("识别题号并自动分题…")
    val regions = ocr.splitQuestions(lines, enhanced.width)
    // 更新回调需要在主线程设置 Bitmap/列表，调用方在 scope.launch 主线程上下文
    onDone(regions)
    onStatus("识别完成：${regions.size} 题 · 倾斜 ${String.format("%.1f", skew)}° · 旋转 ${(q1 + upside) / 2 * 90}°")
}

@Composable
fun CaptureTab(
    modifier: Modifier,
    photo: Bitmap?,
    regions: List<PpOcrEngine.QRegion>,
    boxes: List<Rect>,
    draft: Rect?,
    manualMode: Boolean,
    selected: Set<Int>,
    cameraCapture: ImageCapture?,
    onCameraReady: (ImageCapture) -> Unit,
    onTakePhoto: () -> Unit,
    onPick: () -> Unit,
    onToggleManual: () -> Unit,
    onBoxes: (List<Rect>) -> Unit,
    onDraft: (Rect?) -> Unit,
    onAutoSplit: () -> Unit,
    onStitch: () -> Unit,
    onSelectionChange: (Set<Int>) -> Unit,
    onSaveSelected: () -> Unit
) {
    val context = LocalContext.current
    val lifecycleOwner = LocalLifecycleOwner.current
    val previewView = remember { PreviewView(context) }
    var showCamera by remember { mutableStateOf(true) }

    LaunchedEffect(showCamera) {
        if (!showCamera) return@LaunchedEffect
        val provider = withContext(Dispatchers.IO) { ProcessCameraProvider.getInstance(context).get() }
        val preview = Preview.Builder().build().also { it.setSurfaceProvider(previewView.surfaceProvider) }
        val capture = ImageCapture.Builder().setCaptureMode(ImageCapture.CAPTURE_MODE_MINIMIZE_LATENCY).build()
        onCameraReady(capture)
        try {
            provider.unbindAll()
            provider.bindToLifecycle(lifecycleOwner, CameraSelector.DEFAULT_BACK_CAMERA, preview, capture)
        } catch (_: Exception) { showCamera = false }
    }

    Column(modifier.fillMaxSize().verticalScroll(rememberScrollState()).padding(12.dp)) {
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            Button(onClick = {
                if (showCamera && cameraCapture != null) onTakePhoto() else showCamera = true
            }, modifier = Modifier.weight(1f)) { Text(if (showCamera) "拍照" else "打开相机") }
            OutlinedButton(onClick = onPick, modifier = Modifier.weight(1f)) { Text("相册导入") }
        }
        if (showCamera && photo == null) {
            Spacer(Modifier.height(10.dp))
            AndroidView({ previewView }, Modifier.fillMaxWidth().height(260.dp).clip(RoundedCornerShape(10.dp)))
        }
        photo?.let { bmp ->
            Spacer(Modifier.height(10.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                FilterChip(manualMode, onClick = onToggleManual, label = { Text("手动框选") })
                if (boxes.isNotEmpty()) {
                    AssistChip(onClick = { onBoxes(boxes.dropLast(1)) }, label = { Text("撤销框") })
                    Button(onClick = onStitch) { Text("拼合 ${boxes.size} 段") }
                }
                if (boxes.isNotEmpty()) TextButton(onClick = { onBoxes(emptyList()) }) { Text("清空") }
            }
            Text("自动识别结果（勾选后入库）：", fontSize = 12.sp, color = Color.Gray)
            Spacer(Modifier.height(6.dp))
            SelectableImageView(
                bitmap = bmp, boxes = boxes, draft = draft, regions = regions,
                manualMode = manualMode, onDraft = onDraft,
                onFinishBox = { r -> onBoxes(boxes + r); onDraft(null) },
                onToggleRegion = { idx ->
                    val s = selected.toMutableSet()
                    if (idx in s) s.remove(idx) else s.add(idx)
                    onSelectionChange(s)
                }
            )
            Spacer(Modifier.height(8.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                OutlinedButton(onClick = onAutoSplit, modifier = Modifier.weight(1f)) { Text("重新去手写/分题") }
                Button(onClick = onSaveSelected, modifier = Modifier.weight(1f)) {
                    Text("入库 ${selected.size.ifZero(regions.size)} 题")
                }
            }
        }
        if (regions.isNotEmpty()) {
            Spacer(Modifier.height(10.dp))
            Text("已识别 ${regions.size} 题：", fontWeight = FontWeight.Bold)
            regions.forEachIndexed { i, r ->
                val checked = i in selected
                Row(
                    modifier = Modifier.fillMaxWidth().padding(vertical = 3.dp)
                        .clip(RoundedCornerShape(8.dp)).background(Color.White)
                        .border(1.dp, if (checked) Color(0xFF2B5FD9) else Color.LightGray, RoundedCornerShape(8.dp))
                        .clickable {
                            val s = selected.toMutableSet()
                            if (i in s) s.remove(i) else s.add(i)
                            onSelectionChange(s)
                        }.padding(8.dp),
                    verticalAlignment = Alignment.Top
                ) {
                    Checkbox(checked, onCheckedChange = null, modifier = Modifier.size(20.dp))
                    Spacer(Modifier.width(6.dp))
                    Column {
                        Text("第 ${r.number.ifBlank { "?" }} 题", fontWeight = FontWeight.Bold, fontSize = 13.sp)
                        Text(r.text.take(100), fontSize = 12.sp, color = Color.DarkGray)
                        if (r.formulas.isNotEmpty()) {
                            Text("公式：" + r.formulas.joinToString("；"), fontSize = 11.sp, color = Color(0xFF2B5FD9))
                        }
                    }
                }
            }
        }
    }
}

private fun Int.ifZero(fallback: Int) = if (this == 0) fallback else this

@Composable
fun SelectableImageView(
    bitmap: Bitmap,
    boxes: List<Rect>,
    draft: Rect?,
    regions: List<PpOcrEngine.QRegion>,
    manualMode: Boolean,
    onDraft: (Rect?) -> Unit,
    onFinishBox: (Rect) -> Unit,
    onToggleRegion: (Int) -> Unit
) {
    val img = bitmap.asImageBitmap()
    var start by remember { mutableStateOf<Offset?>(null) }
    Canvas(
        modifier = Modifier.fillMaxWidth()
            .aspectRatio(bitmap.width.toFloat() / bitmap.height.toFloat().coerceAtLeast(1f))
            .clip(RoundedCornerShape(8.dp))
            .border(1.dp, Color.LightGray, RoundedCornerShape(8.dp))
            .background(Color.White)
            .pointerInput(manualMode) {
                if (!manualMode) return@pointerInput
                var lastRect: Rect? = null
                detectDragGestures(
                    onDragStart = { start = it },
                    onDragEnd = {
                        lastRect?.let { onFinishBox(it) }
                        lastRect = null
                        onDraft(null)
                        start = null
                    },
                    onDragCancel = {
                        lastRect = null; onDraft(null); start = null
                    }
                ) { change, _ ->
                    val s = start ?: return@detectDragGestures
                    val w = size.width.toFloat().coerceAtLeast(1f)
                    val h = size.height.toFloat().coerceAtLeast(1f)
                    val x1 = (min(s.x, change.position.x) / w * bitmap.width).roundToInt()
                    val y1 = (min(s.y, change.position.y) / h * bitmap.height).roundToInt()
                    val x2 = (max(s.x, change.position.x) / w * bitmap.width).roundToInt()
                    val y2 = (max(s.y, change.position.y) / h * bitmap.height).roundToInt()
                    val r = Rect(x1, y1, x2.coerceAtLeast(x1 + 4), y2.coerceAtLeast(y1 + 4))
                    lastRect = r
                    onDraft(r)
                }
            }
    ) {
        val sx = size.width / bitmap.width.toFloat()
        val sy = size.height / bitmap.height.toFloat()
        dsScale(size.width / img.width.toFloat(), size.height / img.height.toFloat()) {
            drawImage(img)
        }
        if (!manualMode) {
            regions.forEachIndexed { i, r ->
                drawRect(
                    color = if (i % 2 == 0) Color(0xFF2B5FD9) else Color(0xFFE67E22),
                    topLeft = Offset(r.rect.left * sx, r.rect.top * sy),
                    size = androidx.compose.ui.geometry.Size((r.rect.right - r.rect.left) * sx,
                        (r.rect.bottom - r.rect.top) * sy),
                    style = Stroke(2f, pathEffect = PathEffect.dashPathEffect(floatArrayOf(6f, 4f)))
                )
            }
        } else {
            boxes.forEach {
                drawRect(Color(0xFFE74C3C),
                    topLeft = Offset(it.left * sx, it.top * sy),
                    size = androidx.compose.ui.geometry.Size((it.right - it.left) * sx, (it.bottom - it.top) * sy),
                    style = Stroke(3f))
            }
            draft?.let {
                drawRect(Color(0xFF27AE60),
                    topLeft = Offset(it.left * sx, it.top * sy),
                    size = androidx.compose.ui.geometry.Size((it.right - it.left) * sx, (it.bottom - it.top) * sy),
                    style = Stroke(2f, pathEffect = PathEffect.dashPathEffect(floatArrayOf(5f, 3f))))
            }
        }
    }
}

@Composable
fun NotebookTab(
    modifier: Modifier,
    notebooks: List<Notebook>,
    currentNb: Notebook?,
    questions: List<Question>,
    onSelectNb: (Notebook) -> Unit,
    onCreateNb: () -> Unit,
    onDeleteNb: (Notebook) -> Unit,
    onDeleteQuestion: (Question) -> Unit,
    onEditQuestion: (Question) -> Unit,
    onSearchPrototype: (Question) -> Unit
) {
    Column(modifier.fillMaxSize().padding(12.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("我的错题本", fontSize = 18.sp, fontWeight = FontWeight.Bold)
            Spacer(Modifier.weight(1f))
            TextButton(onClick = onCreateNb) { Text("+ 新建") }
        }
        Row(Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            notebooks.forEach { nb ->
                FilterChip(currentNb?.id == nb.id, onClick = { onSelectNb(nb) },
                    label = { Text("${nb.name} (${nb.subject})") })
            }
        }
        Spacer(Modifier.height(8.dp))
        currentNb?.let {
            Text("${it.name} · 共 ${questions.size} 题", fontSize = 12.sp, color = Color.Gray)
            TextButton(onClick = { onDeleteNb(it) }) { Text("删除该错题本", fontSize = 11.sp, color = Color.Red) }
        }
        LazyColumn(verticalArrangement = Arrangement.spacedBy(8.dp)) {
            items(questions, key = { it.id }) { q ->
                QuestionCard(q, onDelete = { onDeleteQuestion(q) },
                    onEdit = { onEditQuestion(q) }, onSearch = { onSearchPrototype(q) })
            }
        }
    }
}

@Composable
fun QuestionCard(q: Question, onDelete: () -> Unit, onEdit: () -> Unit, onSearch: () -> Unit) {
    val bmp = remember(q.imagePath) { BitmapFactoryCompat.decode(q.imagePath, 700) }
    Column(Modifier.fillMaxWidth().clip(RoundedCornerShape(10.dp)).background(Color.White)
        .border(1.dp, Color.LightGray, RoundedCornerShape(10.dp)).padding(10.dp)) {
        Row(verticalAlignment = Alignment.CenterVertically) {
            Text("第 ${q.number} 题", fontWeight = FontWeight.Bold, fontSize = 14.sp)
            Spacer(Modifier.weight(1f))
            Text(q.source, fontSize = 10.sp, color = Color.Gray)
        }
        Spacer(Modifier.height(4.dp))
        Text(q.text.take(180), fontSize = 12.sp)
        if (q.latex.isNotBlank()) Text(q.latex.take(120), fontSize = 12.sp, color = Color(0xFF2B5FD9))
        bmp?.let {
            Spacer(Modifier.height(6.dp))
            Image(it.asImageBitmap(), null, Modifier.fillMaxWidth().heightIn(max = 220.dp), contentScale = ContentScale.Fit)
        }
        Row {
            TextButton(onClick = onEdit) { Text("编辑") }
            TextButton(onClick = onSearch) { Text("搜清晰原题配图") }
            TextButton(onClick = onDelete, colors = ButtonDefaults.textButtonColors(contentColor = Color.Red)) { Text("删除") }
        }
    }
}

@Composable
fun PrintTab(
    modifier: Modifier,
    notebooks: List<Notebook>,
    currentNb: Notebook?,
    questions: List<Question>,
    selection: Set<String>,
    onSelection: (Set<String>) -> Unit,
    columns: Int,
    onColumns: (Int) -> Unit,
    source: Int,
    onSource: (Int) -> Unit,
    onGenerate: () -> Unit
) {
    Column(modifier.fillMaxSize().padding(12.dp)) {
        Text("生成打印版", fontSize = 18.sp, fontWeight = FontWeight.Bold)
        Spacer(Modifier.height(8.dp))
        Text("题目来源")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(source == 0, onClick = { onSource(0) }, label = { Text("错题本") })
            FilterChip(source == 1, onClick = { onSource(1) }, label = { Text("刚识别的题目") })
        }
        Spacer(Modifier.height(8.dp))
        Text("版式")
        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
            FilterChip(columns == 1, onClick = { onColumns(1) }, label = { Text("一页一列") })
            FilterChip(columns == 2, onClick = { onColumns(2) }, label = { Text("一页两列") })
        }
        Spacer(Modifier.height(8.dp))
        Text(if (source == 0) "${currentNb?.name ?: "错题本"} · ${questions.size} 题（不勾选则全部打印）"
             else "刚识别 ${questions.size} 题", fontSize = 12.sp, color = Color.Gray)
        LazyColumn(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
            items(questions, key = { it.id }) { q ->
                val checked = q.id in selection
                Row(Modifier.fillMaxWidth().clip(RoundedCornerShape(6.dp)).background(Color.White)
                    .clickable {
                        val s = selection.toMutableSet()
                        if (q.id in s) s.remove(q.id) else s.add(q.id)
                        onSelection(s)
                    }.padding(horizontal = 8.dp, vertical = 4.dp), verticalAlignment = Alignment.CenterVertically) {
                    Checkbox(checked, onCheckedChange = null, modifier = Modifier.size(20.dp))
                    Spacer(Modifier.width(6.dp))
                    Text("第 ${q.number} 题  ${q.text.take(40)}", fontSize = 12.sp, maxLines = 1)
                }
            }
        }
        Button(onClick = onGenerate, Modifier.fillMaxWidth()) { Text("生成并打开打印版 PDF") }
    }
}

private object BitmapFactoryCompat {
    fun decode(path: String, maxSide: Int): Bitmap? {
        if (path.isBlank() || !File(path).exists()) return null
        val bounds = android.graphics.BitmapFactory.Options().apply { inJustDecodeBounds = true }
        android.graphics.BitmapFactory.decodeFile(path, bounds)
        val scale = max(1, max(bounds.outWidth, bounds.outHeight) / maxSide)
        val opts = android.graphics.BitmapFactory.Options().apply { inSampleSize = scale }
        return android.graphics.BitmapFactory.decodeFile(path, opts)
    }
}

private fun loadUri(context: android.content.Context, uri: Uri): Bitmap? {
    val stream = context.contentResolver.openInputStream(uri) ?: return null
    val bounds = android.graphics.BitmapFactory.Options().apply { inJustDecodeBounds = true }
    android.graphics.BitmapFactory.decodeStream(stream, null, bounds)
    stream.close()
    val scale = max(1, max(bounds.outWidth, bounds.outHeight) / 1800)
    val opts = android.graphics.BitmapFactory.Options().apply { inSampleSize = scale }
    return context.contentResolver.openInputStream(uri)?.use { android.graphics.BitmapFactory.decodeStream(it, null, opts) }
}
