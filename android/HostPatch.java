import com.android.tools.smali.baksmali.Baksmali;
import com.android.tools.smali.baksmali.BaksmaliOptions;
import com.android.tools.smali.dexlib2.Opcodes;
import com.android.tools.smali.dexlib2.dexbacked.DexBackedDexFile;
import com.android.tools.smali.smali.Smali;
import com.android.tools.smali.smali.SmaliOptions;
import java.io.File;
import java.nio.file.*;
import java.util.*;

/**
 * Rewrites Discord + Aliucord build hosts in a whole dex (Aliucord core / Injector), same rules as
 * the Manager fork's SatucordHosts.kt. Run by android/patch-aliucord.py.
 *
 *   java -cp <smali jars> HostPatch.java <in.dex> <out.dex> <host>
 */
public class HostPatch {
    public static void main(String[] a) throws Exception {
        String host = a[2];
        String[][] rules = {
            {"\"https://builds.aliucord.com/data.json\"", "\"https://" + host + "/aliucord/data.json\""},
            {"\"https://builds.aliucord.com/Aliucord.zip\"", "\"https://" + host + "/aliucord/Aliucord.zip\""},
            {"\"https://discord.com/api/", "\"https://" + host + "/api/"},
            {"\"https://discord.com", "\"https://" + host},
            {"\"https://discordapp.com", "\"https://" + host},
            {"\"https://cdn.discordapp.com", "\"https://" + host},
            {"\"https://media.discordapp.net", "\"https://" + host},
            {"\"discord.com\"", "\"" + host + "\""},
            {"\"cdn.discordapp.com\"", "\"" + host + "\""},
            {"\"media.discordapp.net\"", "\"" + host + "\""},
        };
        Path work = Files.createTempDirectory("hostpatch");
        DexBackedDexFile dex = new DexBackedDexFile(Opcodes.getDefault(), Files.readAllBytes(Paths.get(a[0])));
        BaksmaliOptions bo = new BaksmaliOptions();
        bo.localsDirective = true;
        if (!Baksmali.disassembleDexFile(dex, work.toFile(), 4, bo)) throw new RuntimeException("baksmali failed");
        int changed = 0;
        for (Path p : (Iterable<Path>) Files.walk(work).filter(x -> x.toString().endsWith(".smali"))::iterator) {
            String t = Files.readString(p), o = t;
            for (String[] r : rules) t = t.replace(r[0], r[1]);
            if (!t.equals(o)) { Files.writeString(p, t); changed++; System.out.println("  " + work.relativize(p)); }
        }
        SmaliOptions so = new SmaliOptions();
        so.jobs = 4;
        so.outputDexFile = a[1];
        so.apiLevel = dex.getOpcodes().api;
        if (!Smali.assemble(so, List.of(work.toString()))) throw new RuntimeException("smali failed");
        System.out.println(a[0] + ": " + dex.getClasses().size() + " classes, rewrote " + changed + " -> " + a[1]);
    }
}
