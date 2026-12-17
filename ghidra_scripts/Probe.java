// @category SonyResearch
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;
import ghidra.program.model.mem.MemoryBlock;
import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;

public class Probe extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        try (PrintWriter w = new PrintWriter(args[0], StandardCharsets.UTF_8)) {
            w.println("ImageBase: " + currentProgram.getImageBase());
            for (MemoryBlock b : currentProgram.getMemory().getBlocks()) {
                w.println("BLOCK " + b.getName() + " " + b.getStart() + "-" + b.getEnd() + " exec=" + b.isExecute());
            }
            println("Blocks listed");
            String needle = args.length > 1 ? args[1] : "MovieFileFormat";
            SymbolIterator it = currentProgram.getSymbolTable().getAllSymbols(true);
            int cnt = 0;
            while (it.hasNext()) {
                Symbol s = it.next();
                if (s.getName().contains(needle)) {
                    Address a = s.getAddress();
                    Function f = getFunctionAt(a);
                    if (f == null) f = getFunctionContaining(a);
                    w.println("SYM " + s.getName() + " addr=" + a + " off=" + a.getOffsetAsBigInteger() + " func=" + (f==null?null:f.getEntryPoint()));
                    cnt++;
                    if (cnt > 200) break;
                }
            }
            w.println("count=" + cnt);
        }
    }
}
