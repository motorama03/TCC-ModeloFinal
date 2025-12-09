import ctypes
from ctypes import wintypes, byref, POINTER, Structure, Union, c_wchar, c_uint32, c_int32, c_int64, c_bool
import psutil
import networkx as nx
import matplotlib.pyplot as plt
import sys

WCTP_GETINFO_ALL_FLAGS = 0x7  # WCT_OUT_OF_PROC_FLAG | WCT_OUT_OF_PROC_COM_FLAG | WCT_OUT_OF_PROC_CS_FLAG
WCT_MAX_NODE_COUNT = 16
WCT_OBJNAME_LENGTH = 128
WctThreadType = 8

# Estrutura do Ctypes
class _LOCK_OBJECT(Structure):
    _fields_ = [
        ("ObjectName", c_wchar * WCT_OBJNAME_LENGTH),
        ("Timeout", c_int64),   
        ("Alertable", c_int32)  
    ]

class _THREAD_OBJECT(Structure):
    _fields_ = [
        ("ProcessId", c_uint32),
        ("ThreadId", c_uint32),
        ("WaitTime", c_uint32),
        ("ContextSwitches", c_uint32)
    ]

class _NODE_UNION(Union):
    _fields_ = [
        ("LockObject", _LOCK_OBJECT),
        ("ThreadObject", _THREAD_OBJECT)
    ]

class WAITCHAIN_NODE_INFO(Structure):
    _fields_ = [
        ("ObjectType", c_int32),
        ("ObjectStatus", c_int32),
        ("u", _NODE_UNION)
    ]

# Pointers
PWAITCHAIN_NODE_INFO = POINTER(WAITCHAIN_NODE_INFO)

# Carregando funções advapi32
advapi32 = ctypes.WinDLL("Advapi32", use_last_error=True)

OpenThreadWaitChainSession = advapi32.OpenThreadWaitChainSession
OpenThreadWaitChainSession.argtypes = [wintypes.DWORD, wintypes.LPVOID]
OpenThreadWaitChainSession.restype = wintypes.HANDLE

GetThreadWaitChain = advapi32.GetThreadWaitChain
GetThreadWaitChain.argtypes = [
    wintypes.HANDLE,
    wintypes.LPVOID,
    wintypes.DWORD,
    wintypes.DWORD,
    POINTER(wintypes.DWORD),
    PWAITCHAIN_NODE_INFO,
    POINTER(wintypes.BOOL)
]
GetThreadWaitChain.restype = wintypes.BOOL

CloseThreadWaitChainSession = advapi32.CloseThreadWaitChainSession
CloseThreadWaitChainSession.argtypes = [wintypes.HANDLE]
CloseThreadWaitChainSession.restype = wintypes.BOOL

# Aqui pegamos os id das threads ativas no SO (usando psutil)
def gather_system_thread_ids(limit_processes=None):
    tids = set()
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if limit_processes and proc.pid not in limit_processes:
                continue
            for th in proc.threads():
                tids.add(th.id)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return tids

# Identificamos aqui, as relações entre as threads
def parse_nodes_to_edges(nodes, count):
    edges = []
    i = 0
    while i < count:
        node = nodes[i]
        if node.ObjectType == WctThreadType:
            if i + 2 < count:
                mid = nodes[i+1]
                nxt = nodes[i+2]
                if nxt.ObjectType == WctThreadType and mid.ObjectType != WctThreadType:
                    a_tid = node.u.ThreadObject.ThreadId
                    b_tid = nxt.u.ThreadObject.ThreadId
                    if a_tid != 0 and b_tid != 0:
                        edges.append((int(a_tid), int(b_tid)))
                        i += 3
                        continue
            if i + 1 < count and nodes[i+1].ObjectType == WctThreadType:
                a_tid = node.u.ThreadObject.ThreadId
                b_tid = nodes[i+1].u.ThreadObject.ThreadId
                if a_tid and b_tid:
                    edges.append((int(a_tid), int(b_tid)))
                    i += 2
                    continue
        i += 1
    return edges

# Construindo Grafo a partir dos relacionamentos identificados pela WCT
def build_wait_for_graph(thread_ids, flags=WCTP_GETINFO_ALL_FLAGS):
    handle = OpenThreadWaitChainSession(0, None)
    if not handle:
        raise OSError("OpenThreadWaitChainSession falhou. Você esta rodando como administrador?")

    G = nx.DiGraph()
    try:
        NodeArrayType = WAITCHAIN_NODE_INFO * WCT_MAX_NODE_COUNT

        for tid in sorted(thread_ids):
            node_count = wintypes.DWORD(WCT_MAX_NODE_COUNT)
            nodes = NodeArrayType()
            is_cycle = wintypes.BOOL(False)
            success = GetThreadWaitChain(handle, None, flags, wintypes.DWORD(tid),
                                         byref(node_count), nodes, byref(is_cycle))
            if not success:
                continue

            cnt = node_count.value
            if cnt == 0:
                continue

            edges = parse_nodes_to_edges(nodes, cnt)
            for a, b in edges:
                G.add_node(a)
                G.add_node(b)
                G.add_edge(a, b)

            if is_cycle.value:
                for i in range(cnt):
                    if nodes[i].ObjectType == WctThreadType:
                        tidn = nodes[i].u.ThreadObject.ThreadId
                        if tidn:
                            G.nodes[int(tidn)]["cycle"] = True
    finally:
        CloseThreadWaitChainSession(handle)
    return G

# Aqui plotamos o grafo a partir do NetgraphX e identificamos ciclos com a função nx.find_cycle()
def analisa_plota(G):
    print(f"Nodes: {G.number_of_nodes()}, Edges: {G.number_of_edges()}")
    if G.number_of_edges() == 0:
        print("Não foi encontrado arestas de espera.")
    else:
        try:
            cycle = nx.find_cycle(G, orientation="original")
            print("Ciclo detectado:", cycle)
        except nx.exception.NetworkXNoCycle:
            print("Sem ciclo detectado")

    plt.figure(figsize=(10, 8))
    pos = nx.spring_layout(G, seed=42)
    node_colors = []
    edge_colors = []
    
    try:
        cycle = nx.find_cycle(G, orientation="original")
        cycle_edges = set((u, v) for u, v, _ in cycle)
        cycle_nodes = set()
        for u, v, _ in cycle:
            cycle_nodes.add(u)
            cycle_nodes.add(v)
    except nx.exception.NetworkXNoCycle:
        cycle_edges = set()
        cycle_nodes = set()
    
    if cycle_nodes:
        subG = G.subgraph(cycle_nodes)
        listacentralidade = nx.eigenvector_centrality(subG)
        noestrela = max(listacentralidade, key=listacentralidade.get)
    else:
        noestrela = None
    
    for n in G.nodes():
        print(n)
        if n == noestrela:
            node_colors.append("purple")
        elif n in cycle_nodes:
            node_colors.append("red")
        else:
            node_colors.append("lightblue")
    
    for u, v in G.edges():
        if (u, v) in cycle_edges or (v, u) in cycle_edges:
            edge_colors.append("red")
        else:
            edge_colors.append("black")
    
    nx.draw(G, pos, with_labels=True, node_color=node_colors, edge_color=edge_colors, node_size=800, arrows=True)
    plt.title("System wait-for graph (threads são os nodes)")
    plt.show()

def main(process_filter=None):
    print("Adquirindo o id das threads...")
    tids = gather_system_thread_ids(limit_processes=process_filter)
    print(f"Encontrado {len(tids)} thread ids.")
    G = build_wait_for_graph(tids)
    analisa_plota(G)
    return G

if __name__ == "__main__":
    pid_arg = None
    if len(sys.argv) > 1:
        try:
            pid_arg = int(sys.argv[1])
        except ValueError:
            sys.exit(1)
    if pid_arg:
        main(process_filter=[pid_arg])
    else:
        main()
