# Custom Processor Design, Assembler and Simulation Tool
# Group 6, Section B
# Member 1: Muhammad Absaar Munawar (01-134242-070)
# Member 2: Dummy Member (01-134242-151)
# Run this one file in Spyder / Python. It assembles and runs all
# programs, prints listings, traces and metrics, then shows 4 graphs.
 
import matplotlib.pyplot as plt
import numpy as np
 
# ---------------- Group parameters ----------------
A = 70                 # last three digits of 01-134242-070
B = 151                # last three digits of 01-134242-151
S = 5
T = A + B + S          # 226
K = T % 16             # opcode key = 2
N = 5 + (A % 6)        # loop count = 9
M = 2 + (B % 3)        # memory cost = 3 cycles
 
# T % 7 = 2, so the assigned extra instruction is AND.
# DEC is the self-designed instruction.
ALL = ["HLT", "LDI", "LD", "ST", "LDX", "STX", "MOV", "ADD",
       "SUB", "CMP", "JMP", "JZ", "JNZ", "JN", "AND", "DEC"]
OPCODES = {name: (K + i) % 16 for i, name in enumerate(ALL)}
NAMES = {code: name for name, code in OPCODES.items()}
 
# ---------------- Assembly programs ----------------
PROGRAM_1 = [
    "DATA 128: 70, 151",
    "LD R1, 128",       # R1 = a = 70
    "LD R2, 129",       # R2 = b = 151
    "MOV R3, R1",
    "ADD R3, R2",       # R3 = a + b = 221
    "ST R3, 200",
    "MOV R4, R1",
    "SUB R4, R2",       # R4 = a - b = -81
    "ST R4, 201",
    "HLT",
]
 
PROGRAM_2 = [           # Option 1: N x 7 by repeated addition (N = 9)
    "LDI R1, 0",        # R1 = sum
    "LDI R2, 0",        # R2 = i, how many times 7 is added
    "LDI R3, 7",        # R3 = value added each time
    "LDI R4, 1",        # R4 = step
    "LDI R5, 9",        # R5 = N, stop value
    "loop: ADD R1, R3", # sum = sum + 7
    "ADD R2, R4",       # i = i + 1
    "CMP R2, R5",
    "JNZ loop",
    "ST R1, 250",       # answer 63 at address 250
    "HLT",
]
 
PROGRAM_3 = [           # Option 2: smallest element of the array
    "DATA 128: 70, 151, 25, 9, 221, 60, 25, 7",
    "LDI R1, 255",      # R1 = smallest so far (bigger than every element)
    "LDI R2, 128",      # R2 = address of current element
    "LDI R3, 8",        # R3 = elements left
    "LDI R4, 1",        # R4 = step
    "loop: LDX R5, R2", # R5 = memory[R2], current element
    "CMP R5, R1",       # negative result means R5 is smaller
    "JN smaller",
    "JMP next",
    "smaller: MOV R1, R5",
    "next: ADD R2, R4", # next address
    "SUB R3, R4",       # one element done; Z = 1 at the end
    "JNZ loop",
    "ST R1, 251",       # answer 7 at address 251
    "HLT",
]
 
PROGRAM_2_OPTIMIZED = [  # Uses self-designed DEC, counts down
    "LDI R1, 0",        # R1 = sum
    "LDI R2, 9",        # R2 = N, counts down to 0
    "LDI R3, 7",        # R3 = value added each time
    "loop: ADD R1, R3", # sum = sum + 7
    "DEC R2",           # R2 = R2 - 1 and set flags
    "JNZ loop",
    "ST R1, 250",       # same answer: 63
    "HLT",
]
 
AND_DEMO = [            # Assigned extra instruction demo
    "LDI R1, 12",       # 12 = 1100 in binary
    "LDI R2, 10",       # 10 = 1010 in binary
    "AND R1, R2",       # 1100 AND 1010 = 1000 = 8
    "ST R1, 240",
    "LDI R1, 45",       # 45 = 101101 in binary
    "LDI R2, 15",       # 15 = 001111, mask for lower 4 bits
    "AND R1, R2",       # 101101 AND 001111 = 001101 = 13
    "ST R1, 241",
    "HLT",
]
 
PROGRAMS = {
    "Program 1": PROGRAM_1,
    "Program 2": PROGRAM_2,
    "Program 3": PROGRAM_3,
    "Program 2 Optimized": PROGRAM_2_OPTIMIZED,
    "AND Demo": AND_DEMO,
}
 
 
# ---------------- Two-pass assembler ----------------
def reg_number(text):
    number = int(text[1:])        # "R3" -> 3
    if not text.upper().startswith("R") or not 0 <= number <= 7:
        raise ValueError(f"Bad register: {text} (use R0 to R7)")
    return number
 
 
def assemble(lines):
    labels = {}
    data = {}
    clean = []                    # (address, instruction text)
 
    # Pass 1: remove comments, record labels, collect DATA.
    address = 0
    for line in lines:
        text = line.split(";")[0].split("#")[0].strip()
        if text == "":
            continue
        if text.upper().startswith("DATA"):
            left, right = text.split(":")
            start = int(left.split()[1])
            values = [int(v) for v in right.split(",")]
            for i, value in enumerate(values):
                data[start + i] = value & 0xFFFF
            continue
        if ":" in text:           # a label, e.g. loop: ADD R1, R2
            label, text = text.split(":", 1)
            labels[label.strip().lower()] = address
            text = text.strip()
            if text == "":
                continue
        clean.append((address, text))
        address += 1
 
    # Pass 2: convert each instruction to one 16-bit word.
    words = []
    listing = []
    for address, text in clean:
        parts = text.replace(",", " ").split()
        op = parts[0].upper()
        args = parts[1:]
        if op not in OPCODES:
            raise ValueError(f"Unknown instruction: {op}")
        code = OPCODES[op]
 
        if op == "HLT":
            word = code << 12
        elif op in ("LDI", "LD", "ST"):                    # immediate
            if not 0 <= int(args[1]) <= 255:
                raise ValueError(f"Value must be 0 to 255: {text}")
            word = (code << 12) | (reg_number(args[0]) << 8) | int(args[1])
        elif op in ("LDX", "STX", "MOV", "ADD", "SUB", "CMP", "AND"):  # register
            word = (code << 12) | (reg_number(args[0]) << 8) \
                   | (reg_number(args[1]) << 4)
        elif op == "DEC":                                  # one register
            word = (code << 12) | (reg_number(args[0]) << 8)
        else:                                              # jump
            target = labels.get(args[0].lower())
            if target is None:
                target = int(args[0])
            if not 0 <= target <= 255:
                raise ValueError(f"Jump address must be 0 to 255: {text}")
            word = (code << 12) | target
 
        words.append(word)
        listing.append((address, word, text))
 
    return words, data, listing
 
 
# ---------------- CPU simulator ----------------
def run(words, data, memory_cost=M, show_trace=True):
    memory = [0] * 256
    for i, word in enumerate(words):
        memory[i] = word
    for address, value in data.items():
        memory[address] = value
 
    registers = [0] * 8           # R0 to R7
    pc = 0
    z_flag = 0
    n_flag = 0
    cycles = 0
    instruction_count = 0
    memory_accesses = 0
    mix = {}
    trace = []
 
    for step in range(1, 1001):   # safety limit, stops infinite loops
        current_pc = pc
        ir = memory[pc]           # FETCH
        op = NAMES[ir >> 12]      # DECODE
        rd = (ir >> 8) & 0xF
        rs = (ir >> 4) & 0xF
        value = ir & 0xFF
        pc += 1
        jump_taken = False
 
        # EXECUTE (only from the machine code in memory)
        if op == "HLT":
            pass
        elif op == "LDI":
            registers[rd] = value
        elif op == "LD":
            registers[rd] = memory[value]
        elif op == "ST":
            memory[value] = registers[rd]
        elif op == "LDX":
            registers[rd] = memory[registers[rs] % 256]
        elif op == "STX":
            memory[registers[rs] % 256] = registers[rd]
        elif op == "MOV":
            registers[rd] = registers[rs]
        elif op == "ADD":
            registers[rd] = (registers[rd] + registers[rs]) & 0xFFFF
            z_flag = int(registers[rd] == 0)
            n_flag = int(registers[rd] >= 0x8000)
        elif op == "SUB":
            registers[rd] = (registers[rd] - registers[rs]) & 0xFFFF
            z_flag = int(registers[rd] == 0)
            n_flag = int(registers[rd] >= 0x8000)
        elif op == "CMP":
            result = (registers[rd] - registers[rs]) & 0xFFFF
            z_flag = int(result == 0)
            n_flag = int(result >= 0x8000)
        elif op == "AND":
            registers[rd] = registers[rd] & registers[rs]
            z_flag = int(registers[rd] == 0)
            n_flag = int(registers[rd] >= 0x8000)
        elif op == "DEC":
            registers[rd] = (registers[rd] - 1) & 0xFFFF
            z_flag = int(registers[rd] == 0)
            n_flag = int(registers[rd] >= 0x8000)
        elif op == "JMP":
            pc = value
            jump_taken = True
        elif op == "JZ" and z_flag == 1:
            pc = value
            jump_taken = True
        elif op == "JNZ" and z_flag == 0:
            pc = value
            jump_taken = True
        elif op == "JN" and n_flag == 1:
            pc = value
            jump_taken = True
 
        # Performance counters
        if op in ("LD", "ST", "LDX", "STX"):
            cost = memory_cost
            memory_accesses += 1
        elif jump_taken:
            cost = 2
        else:
            cost = 1
        cycles += cost
        instruction_count += 1
        mix[op] = mix.get(op, 0) + 1
 
        regs_text = " ".join(f"R{i}={registers[i]}" for i in range(8))
        trace.append(f"{step:<5}{current_pc:<5}{ir:04X}  {op:<5}"
                     f"{regs_text}  Z={z_flag} N={n_flag}  cycles={cycles}")
        if op == "HLT":
            break
 
    if show_trace:
        print("Step PC   IR    Op    Registers after execution"
              "                         Flags  Total")
        for line in trace:
            print(line)
 
    return {
        "registers": registers,
        "memory": memory,
        "z": z_flag,
        "n": n_flag,
        "instructions": instruction_count,
        "cycles": cycles,
        "cpi": cycles / instruction_count,
        "memory_accesses": memory_accesses,
        "mix": mix,
        "trace": trace,
    }
 
 
def show_program(title, lines):
    words, data, listing = assemble(lines)
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)
    print("Machine-code listing (address, hex code, source):")
    for address, word, text in listing:
        print(f"  {address:02d}  {word:04X}  {text}")
    if data:
        print("DATA in memory:", data)
    print("\nExecution trace:")
    result = run(words, data)
    print(f"\nInstructions executed : {result['instructions']}")
    print(f"Total cycles          : {result['cycles']}")
    print(f"CPI                   : {result['cpi']:.3f}")
    print(f"Memory accesses       : {result['memory_accesses']}")
    print(f"Instruction mix       : {result['mix']}")
    return result, words, data
 
 
# ---------------- Graphs ----------------
def show_graphs(results, assembled):
    # 1) Bar chart: total cycles of the three programs
    labels = np.array(["Program 1", "Program 2", "Program 3"])
    values = np.array([results[name]["cycles"] for name in labels])
    plt.figure()
    plt.bar(labels, values, color=["#2E6FA7", "#3A9A6B", "#E08A2E"])
    for i, value in enumerate(values):
        plt.text(i, value + 1, str(value), ha="center")
    plt.title("Total Cycles per Program")
    plt.ylabel("Cycles")
    plt.tight_layout()
 
    # 2) Bar chart: original vs optimized Program 2
    labels = np.array(["Original", "Optimized (DEC)"])
    values = np.array([results["Program 2"]["cycles"],
                       results["Program 2 Optimized"]["cycles"]])
    plt.figure()
    plt.bar(labels, values, color=["#2E6FA7", "#3A9A6B"])
    for i, value in enumerate(values):
        plt.text(i, value + 1, str(value), ha="center")
    plt.title("Program 2: Original vs Optimized Cycles")
    plt.ylabel("Cycles")
    plt.tight_layout()
 
    # 3) Pie chart: instruction mix of Programs 1 to 3 combined
    mix = {}
    for name in ("Program 1", "Program 2", "Program 3"):
        for op, count in results[name]["mix"].items():
            mix[op] = mix.get(op, 0) + count
    plt.figure()
    plt.pie(np.array(list(mix.values())), labels=list(mix.keys()),
            autopct="%1.0f%%")
    plt.title("Instruction Mix (Programs 1-3 Combined)")
    plt.tight_layout()
 
    # 4) Line graph: effect of memory cost M from 1 to 5
    plt.figure()
    m_values = np.array([1, 2, 3, 4, 5])
    for name in ("Program 1", "Program 2", "Program 3"):
        words, data = assembled[name]
        cycles = [run(words, data, memory_cost=int(m),
                      show_trace=False)["cycles"] for m in m_values]
        plt.plot(m_values, np.array(cycles), marker="o", label=name)
    plt.title("Effect of Memory Cost M on Total Cycles")
    plt.xlabel("Memory cost M (cycles)")
    plt.ylabel("Total cycles")
    plt.xticks(m_values)
    plt.grid(True)
    plt.legend()
    plt.tight_layout()
 
    plt.show()
 
 
# ---------------- Main ----------------
def main():
    print("Group 6 - Muhammad Absaar Munawar - 01-134242-070")
    print("Group 6 - Dummy Member - 01-134242-151")
    print(f"a={A}, b={B}, S={S}, T={T}, K={K:X}, N={N}, M={M}")
    print("Assigned extra instruction: AND (row T mod 7 = 2)")
    print("Self-designed instruction : DEC")
    print("Opcode table:", {name: format(code, "X")
                            for name, code in OPCODES.items()})
 
    results = {}
    assembled = {}
    for title, lines in PROGRAMS.items():
        result, words, data = show_program(title, lines)
        results[title] = result
        assembled[title] = (words, data)
 
    p1 = results["Program 1"]["memory"]
    signed = p1[201] - 65536 if p1[201] >= 32768 else p1[201]
    print("\n" + "=" * 70)
    print("FINAL ANSWERS")
    print(f"Program 1: memory[200] = {p1[200]} (a + b), "
          f"memory[201] = {p1[201]} = {signed} signed (a - b)")
    print(f"Program 2: memory[250] = "
          f"{results['Program 2']['memory'][250]} (9 x 7 by repeated addition)")
    print(f"Program 3: memory[251] = "
          f"{results['Program 3']['memory'][251]} (smallest element)")
    print(f"Optimized: memory[250] = "
          f"{results['Program 2 Optimized']['memory'][250]} (same answer)")
    demo = results["AND Demo"]["memory"]
    print(f"AND demo : memory[240] = {demo[240]} (12 AND 10), "
          f"memory[241] = {demo[241]} (45 AND 15)")
 
    show_graphs(results, assembled)
 
 
if __name__ == "__main__":
    main()
