// Decompile functions, creating Thumb functions on demand when they were not auto-discovered.
// @category SonyResearch

import ghidra.app.decompiler.DecompInterface;
import ghidra.app.decompiler.DecompileResults;
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.lang.Register;
import ghidra.program.model.listing.Function;

import java.io.PrintWriter;
import java.math.BigInteger;
import java.nio.charset.StandardCharsets;

public class ForceDecompile extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 2) {
            println("Usage: ForceDecompile.java <output.c> <address> [address ...]");
            return;
        }
        Register tmode = currentProgram.getProgramContext().getRegister("TMode");
        if (tmode == null) {
            println("TMode register not found");
        }
        DecompInterface decompiler = new DecompInterface();
        decompiler.openProgram(currentProgram);
        try (PrintWriter writer = new PrintWriter(args[0], StandardCharsets.UTF_8)) {
            for (int i = 1; i < args.length; i++) {
                long raw = Long.decode(args[i]);
                Address address = toAddr(raw);
                Function function = getFunctionAt(address);
                if (function == null) {
                    function = getFunctionContaining(address);
                }
                if (function == null) {
                    try {
                        if (tmode != null) {
                            currentProgram.getProgramContext().setValue(tmode, address, address.add(8), BigInteger.ONE);
                        }
                        disassemble(address);
                        function = createFunction(address, null);
                    } catch (Exception e) {
                        writer.println("/* ===== TARGET " + args[i] + " create failed: " + e + " ===== */");
                        continue;
                    }
                }
                writer.println("/* ===== TARGET " + args[i] + " =====");
                if (function == null) {
                    writer.println("No function at " + args[i]);
                    writer.println("*/");
                    continue;
                }
                writer.println("Function: " + function.getName() + " @ " + function.getEntryPoint());
                writer.println("Direct callers:");
                for (Function caller : function.getCallingFunctions(monitor)) {
                    writer.println("  " + caller.getName() + " @ " + caller.getEntryPoint());
                }
                writer.println("*/");
                DecompileResults results = decompiler.decompileFunction(function, 120, monitor);
                if (!results.decompileCompleted()) {
                    writer.println("Decompilation failed: " + results.getErrorMessage());
                    continue;
                }
                writer.println(results.getDecompiledFunction().getC());
            }
        } finally {
            decompiler.dispose();
        }
        println("Wrote decompilation to " + args[0]);
    }
}
