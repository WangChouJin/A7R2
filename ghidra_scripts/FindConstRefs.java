// Find instructions mentioning selected scalar constants.
// @category SonyResearch

import ghidra.app.script.GhidraScript;
import ghidra.program.model.lang.OperandType;
import ghidra.program.model.listing.Function;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.scalar.Scalar;

public class FindConstRefs extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) {
            println("Usage: FindConstRefs.java <prefix-regex> <value> [value ...]");
            return;
        }
        String mnemonicFilter = args[0];
        long[] values = new long[args.length - 1];
        for (int i = 1; i < args.length; i++) {
            values[i - 1] = Long.decode(args[i]);
        }
        for (Instruction ins : currentProgram.getListing().getInstructions(true)) {
            if (!ins.getMnemonicString().toLowerCase().matches(mnemonicFilter.toLowerCase())) {
                continue;
            }
            boolean hit = false;
            for (int op = 0; op < ins.getNumOperands() && !hit; op++) {
                for (Object obj : ins.getOpObjects(op)) {
                    if (obj instanceof Scalar) {
                        long v = ((Scalar) obj).getUnsignedValue();
                        for (long target : values) {
                            if (v == target) {
                                hit = true;
                            }
                        }
                    }
                }
            }
            if (hit) {
                Function f = getFunctionContaining(ins.getAddress());
                println((f == null ? "?" : f.getName()) + "@" + ins.getAddress() + " " + ins);
            }
        }
    }
}
