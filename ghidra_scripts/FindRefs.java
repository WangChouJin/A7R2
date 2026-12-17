// List references to given addresses, plus containing function info.
// @category SonyResearch

import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Function;
import ghidra.program.model.symbol.Reference;
import ghidra.program.model.symbol.ReferenceIterator;

import java.io.PrintWriter;
import java.nio.charset.StandardCharsets;

public class FindRefs extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) {
            return;
        }
        try (PrintWriter writer = new PrintWriter(args[0], StandardCharsets.UTF_8)) {
            for (int i = 1; i < args.length; i++) {
                long raw = Long.decode(args[i]);
                Address address = toAddr(raw);
                writer.println("=== ADDRESS " + address + " ===");
                Function f = getFunctionContaining(address);
                if (f != null) {
                    writer.println("containing function: " + f.getName() + " @ " + f.getEntryPoint());
                    for (ghidra.program.model.address.AddressRange r : f.getBody().getAddressRanges()) {
                        writer.println("  body range: " + r.getMinAddress() + " - " + r.getMaxAddress());
                    }
                } else {
                    writer.println("containing function: none");
                }
                ReferenceIterator it = currentProgram.getReferenceManager().getReferencesTo(address);
                int count = 0;
                while (it.hasNext()) {
                    Reference ref = it.next();
                    writer.println("  from " + ref.getFromAddress() + " type=" + ref.getReferenceType());
                    Function cf = getFunctionContaining(ref.getFromAddress());
                    if (cf != null) {
                        writer.println("    in function " + cf.getName() + " @ " + cf.getEntryPoint());
                    }
                    count++;
                }
                writer.println("total refs: " + count);
            }
        }
    }
}
