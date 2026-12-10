// 文字列の一覧、関数名の一覧、全関数の疑似コードをファイルに書き出す。
// 使い方: analyzeHeadless <proj> <name> -import <binary> -postScript ExportAll.java <出力フォルダ>
//@category Export

import java.io.File;
import java.io.PrintWriter;

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.data.StringDataInstance;
import ghidra.program.model.listing.Data;
import ghidra.program.model.listing.DataIterator;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.mem.MemoryBlock;

public class ExportAll extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        File outDir = new File(args[0]);
        outDir.mkdirs();

        // 1. Ghidra が文字列と認識したデータ
        int nStrings = 0;
        try (PrintWriter w = new PrintWriter(new File(outDir, "strings.tsv"), "UTF-8")) {
            DataIterator it = currentProgram.getListing().getDefinedData(true);
            while (it.hasNext()) {
                Data d = it.next();
                StringDataInstance s = StringDataInstance.getStringDataInstance(d);
                if (s == null || s == StringDataInstance.NULL_INSTANCE) continue;
                String v = s.getStringValue();
                if (v == null) continue;
                MemoryBlock b = currentProgram.getMemory().getBlock(d.getAddress());
                w.println(d.getAddress() + "\t" + (b == null ? "?" : b.getName()) + "\t"
                        + v.replace("\\", "\\\\").replace("\n", "\\n").replace("\t", "\\t"));
                nStrings++;
            }
        }

        // 2. 関数の一覧と 3. 疑似コード
        DecompInterface decomp = new DecompInterface();
        decomp.openProgram(currentProgram);
        int nFuncs = 0, nDecomp = 0, nFail = 0;
        long t0 = System.currentTimeMillis();
        try (PrintWriter fw = new PrintWriter(new File(outDir, "functions.tsv"), "UTF-8");
             PrintWriter cw = new PrintWriter(new File(outDir, "decompiled.c"), "UTF-8")) {
            FunctionIterator fit = currentProgram.getFunctionManager().getFunctions(true);
            while (fit.hasNext()) {
                Function f = fit.next();
                MemoryBlock b = currentProgram.getMemory().getBlock(f.getEntryPoint());
                String block = b == null ? "?" : b.getName();
                fw.println(f.getEntryPoint() + "\t" + block + "\t" + f.getBody().getNumAddresses()
                        + "\t" + (f.isThunk() ? "thunk" : "func") + "\t" + f.getName(true));
                nFuncs++;
                if (f.isExternal() || f.isThunk() || !"__text".equals(block)) continue;
                DecompileResults r = decomp.decompileFunction(f, 120, monitor);
                cw.println("// ==== FUNCTION " + f.getEntryPoint() + " " + f.getName(true)
                        + " (" + f.getBody().getNumAddresses() + " bytes)");
                if (r != null && r.decompileCompleted()) {
                    cw.println(r.getDecompiledFunction().getC());
                    nDecomp++;
                } else {
                    cw.println("// DECOMPILE FAILED: " + (r == null ? "null" : r.getErrorMessage()));
                    nFail++;
                }
            }
        }
        long ms = System.currentTimeMillis() - t0;
        try (PrintWriter w = new PrintWriter(new File(outDir, "summary.txt"), "UTF-8")) {
            w.println("program=" + currentProgram.getName());
            w.println("language=" + currentProgram.getLanguageID() + " compiler=" + currentProgram.getCompilerSpec().getCompilerSpecID());
            w.println("strings=" + nStrings);
            w.println("functions=" + nFuncs);
            w.println("decompiled=" + nDecomp + " failed=" + nFail + " decompile_ms=" + ms);
        }
        println("ExportAll done: " + outDir);
    }
}
