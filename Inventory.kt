import com.intellij.openapi.util.Disposer
import com.intellij.psi.PsiErrorElement
import com.intellij.psi.util.PsiTreeUtil
import org.jetbrains.kotlin.cli.jvm.compiler.EnvironmentConfigFiles
import org.jetbrains.kotlin.cli.jvm.compiler.KotlinCoreEnvironment
import org.jetbrains.kotlin.config.CompilerConfiguration
import org.jetbrains.kotlin.psi.*
import java.io.File

private fun signature(d: KtDeclaration): String {
    fun before(node: com.intellij.psi.PsiElement?) =
        node?.let { d.text.take(it.textRange.startOffset - d.textRange.startOffset) } ?: d.text
    val text = when (d) {
        is KtClassOrObject -> before(d.superTypeListEntries.firstOrNull() ?: d.body).trimEnd(' ', ':', '\n') +
            d.superTypeListEntries.mapNotNull { it.typeReference?.text }.joinToString(", ")
                .let { if (it.isEmpty()) "" else " : $it" }
        is KtNamedFunction -> before(d.equalsToken ?: d.bodyBlockExpression)
        is KtProperty -> {
            val initializer = d.initializer
            when {
                d.accessors.isNotEmpty() -> before(d.accessors.first())
                initializer != null && initializer.text.length > 60 -> before(d.equalsToken)
                else -> d.text
            }
        }
        is KtSecondaryConstructor -> "constructor${d.valueParameterList?.text}"
        is KtClassInitializer -> "init"
        is KtPropertyAccessor -> if (d.isGetter) "get()" else "set"
        else -> d.text
    }
    val clean = PsiTreeUtil.findChildrenOfType(d, KtAnnotationEntry::class.java)
        .fold(text) { result, annotation -> result.replace(annotation.text, "") }
    return clean.replace(Regex("""(?s)/\*.*?\*/|//[^\n]*"""), "")
        .replace(Regex("""\s+"""), " ").trim().replace("( ", "(").replace(" )", ")")
}

fun main(args: Array<String>) {
    val lifetime = Disposer.newDisposable()
    try {
        val env = KotlinCoreEnvironment.createForProduction(
            lifetime, CompilerConfiguration(), EnvironmentConfigFiles.JVM_CONFIG_FILES
        )
        val factory = KtPsiFactory(env.project, false)
        for (path in args) {
            val source = File(path).readText()
            val file = factory.createFile(File(path).name, source)
            check(PsiTreeUtil.findChildOfType(file, PsiErrorElement::class.java) == null) { path }
            for (d in PsiTreeUtil.findChildrenOfType(file, KtDeclaration::class.java)) {
                if (d is KtParameter && !d.hasValOrVar() || d is KtFunctionLiteral ||
                    d is KtProperty && d.isLocal || d is KtDestructuringDeclaration ||
                    d is KtDestructuringDeclarationEntry) continue
                fun name(node: KtDeclaration): String = when (node) {
                    is KtConstructor<*> -> "constructor"
                    is KtClassInitializer -> "init"
                    is KtPropertyAccessor -> if (node.isGetter) "get" else "set"
                    is KtObjectDeclaration -> node.name ?: "anonymous"
                    else -> checkNotNull(node.name) { node.text }
                }
                val parents = generateSequence(d.parent) { it.parent }
                    .filterIsInstance<KtDeclaration>()
                    .filter { it !is KtFunctionLiteral && it !is KtConstructor<*> }
                    .map(::name).toList().asReversed()
                val start = d.textRange.startOffset
                val end = if (d is KtClassOrObject) d.body?.textRange?.startOffset else null
                println(listOf(path, file.packageFqName, (parents + name(d)).joinToString("."),
                    d.javaClass.simpleName, start, end ?: d.textRange.endOffset, signature(d)).joinToString("\t"))
            }
        }
    } finally {
        Disposer.dispose(lifetime)
    }
}
