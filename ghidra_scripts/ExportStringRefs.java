// Export printable strings, references, functions and symbols from a Ghidra program.
// @category SonyResearch

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.FunctionIterator;
import ghidra.program.model.mem.MemoryBlock;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.Symbol;
import ghidra.program.model.symbol.SymbolIterator;

import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

public class ExportStringRefs extends GhidraScript {
    private boolean isPrintable(byte value) {
        int unsigned = value & 0xff;
        return unsigned >= 0x20 && unsigned <= 0x7e;
    }

    private String escape(String value) {
        return value.replace("\\", "\\\\").replace("\t", "\\t").replace("\n", "\\n").replace("\r", "\\r");
    }

    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length == 0) {
            println("Usage: ExportStringRefs.java <output.tsv> [regex ...]");
            return;
        }
        String output = args[0];
        List<Pattern> patterns = new ArrayList<>();
        for (int i = 1; i < args.length; i++) {
            patterns.add(Pattern.compile(args[i], Pattern.CASE_INSENSITIVE));
        }

        try (PrintWriter writer = new PrintWriter(output, StandardCharsets.UTF_8)) {
            writer.println("#PROGRAM\t" + currentProgram.getName());
            writer.println("#EXECUTABLE\t" + currentProgram.getExecutableFormat());
            writer.println("#LANGUAGE\t" + currentProgram.getLanguageID().getIdAsString());
            writer.println("#IMAGE_BASE\t" + currentProgram.getImageBase());
            writer.println("#PATTERNS\t" + patterns.size());

            FunctionIterator functions = currentProgram.getFunctionManager().getFunctions(true);
            while (functions.hasNext() && !monitor.isCancelled()) {
                Function function = functions.next();
                writer.println(
                    "FUNC\t" + function.getEntryPoint() +
                    "\t" + escape(function.getName()) +
                    "\t" + function.getBody().getNumAddresses()
                );
            }

            SymbolIterator symbols = currentProgram.getSymbolTable().getAllSymbols(true);
            while (symbols.hasNext() && !monitor.isCancelled()) {
                Symbol symbol = symbols.next();
                if (!symbol.isGlobal()) {
                    continue;
                }
                writer.println(
                    "SYMBOL\t" + symbol.getAddress() +
                    "\t" + escape(symbol.getName()) +
                    "\t" + symbol.getSymbolType()
                );
            }

            for (MemoryBlock block : currentProgram.getMemory().getBlocks()) {
                if (!block.isInitialized() || block.getSize() > Integer.MAX_VALUE) {
                    continue;
                }
                byte[] data = new byte[(int) block.getSize()];
                block.getBytes(block.getStart(), data);
                int index = 0;
                while (index < data.length && !monitor.isCancelled()) {
                    if (!isPrintable(data[index])) {
                        index++;
                        continue;
                    }
                    int start = index;
                    while (index < data.length && isPrintable(data[index])) {
                        index++;
                    }
                    int length = index - start;
                    if (length < 4) {
                        continue;
                    }
                    String value = new String(data, start, length, StandardCharsets.US_ASCII);
                    boolean matches = patterns.isEmpty();
                    for (Pattern pattern : patterns) {
                        Matcher matcher = pattern.matcher(value);
                        if (matcher.find()) {
                            matches = true;
                            break;
                        }
                    }
                    if (!matches) {
                        continue;
                    }
                    Address address = block.getStart().add(start);
                    Set<String> references = new LinkedHashSet<>();
                    for (long delta = 0; delta < length; delta++) {
                        Address stringAddress = address.add(delta);
                        for (Reference reference : currentProgram.getReferenceManager().getReferencesTo(stringAddress)) {
                            Function source = getFunctionContaining(reference.getFromAddress());
                            references.add(
                                (source == null ? "?" : source.getName()) +
                                "@" + reference.getFromAddress()
                            );
                            for (Reference indirect : currentProgram.getReferenceManager().getReferencesTo(reference.getFromAddress())) {
                                Function indirectSource = getFunctionContaining(indirect.getFromAddress());
                                references.add(
                                    "via:" + (indirectSource == null ? "?" : indirectSource.getName()) +
                                    "@" + indirect.getFromAddress() +
                                    "->" + reference.getFromAddress()
                                );
                            }
                        }
                    }
                    writer.println(
                        "STRING\t" + address +
                        "\t" + escape(value) +
                        "\t" + escape(String.join(";", references))
                    );
                }
            }
        }
        println("Wrote Ghidra evidence to " + output);
    }
}
