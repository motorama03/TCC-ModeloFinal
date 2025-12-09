#include <windows.h>
#include <thread>
#include <vector>
#include <chrono>
#include <iostream>

HANDLE r1, r2, r3, r4;
HANDLE barreira;

// ================================
// CICLO PRINCIPAL – DEADLOCK REAL
// ================================
void t1() { WaitForSingleObject(r1, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r2, INFINITE); }
void t2() { WaitForSingleObject(r2, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r3, INFINITE); }
void t3() { WaitForSingleObject(r3, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r4, INFINITE); }
void t4() { WaitForSingleObject(r4, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r1, INFINITE); }

// =======================================
// THREADS CONECTADAS AO CICLO PRINCIPAL
// Todas usam apenas os recursos r1–r4
// Não formam ciclos, mas criam arestas
// =======================================
void t5()  { WaitForSingleObject(r1, INFINITE); WaitForSingleObject(barreira, INFINITE); }
void t6()  { WaitForSingleObject(r2, INFINITE); WaitForSingleObject(barreira, INFINITE); }
void t7()  { WaitForSingleObject(r3, INFINITE); WaitForSingleObject(barreira, INFINITE); }
void t8()  { WaitForSingleObject(r4, INFINITE); WaitForSingleObject(barreira, INFINITE); }

void t9()  { WaitForSingleObject(r1, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r3, INFINITE); }
void t10() { WaitForSingleObject(r2, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r4, INFINITE); }

void t11() { WaitForSingleObject(r3, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r1, INFINITE); }
void t12() { WaitForSingleObject(r4, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r2, INFINITE); }

void t13() { WaitForSingleObject(r1, INFINITE); WaitForSingleObject(barreira, INFINITE); }
void t14() { WaitForSingleObject(r2, INFINITE); WaitForSingleObject(barreira, INFINITE); }
void t15() { WaitForSingleObject(r3, INFINITE); WaitForSingleObject(barreira, INFINITE); }
void t16() { WaitForSingleObject(r4, INFINITE); WaitForSingleObject(barreira, INFINITE); }

void t17() { WaitForSingleObject(r1, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r4, INFINITE); }
void t18() { WaitForSingleObject(r2, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r1, INFINITE); }
void t19() { WaitForSingleObject(r3, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r2, INFINITE); }
void t20() { WaitForSingleObject(r4, INFINITE); WaitForSingleObject(barreira, INFINITE); WaitForSingleObject(r3, INFINITE); }

int main() {

    // Recursos ÚNICOS (todos do mesmo grafo)
    r1 = CreateMutex(NULL, FALSE, NULL);
    r2 = CreateMutex(NULL, FALSE, NULL);
    r3 = CreateMutex(NULL, FALSE, NULL);
    r4 = CreateMutex(NULL, FALSE, NULL);

    barreira = CreateEvent(NULL, TRUE, FALSE, NULL);

    std::vector<std::thread> th;

    // ciclo principal
    th.emplace_back(t1); th.emplace_back(t2); th.emplace_back(t3); th.emplace_back(t4);

    // threads conectadas (sem ciclos)
    th.emplace_back(t5);  th.emplace_back(t6);  th.emplace_back(t7);  th.emplace_back(t8);
    th.emplace_back(t9);  th.emplace_back(t10); th.emplace_back(t11); th.emplace_back(t12);
    th.emplace_back(t13); th.emplace_back(t14); th.emplace_back(t15); th.emplace_back(t16);
    th.emplace_back(t17); th.emplace_back(t18); th.emplace_back(t19); th.emplace_back(t20);

    std::this_thread::sleep_for(std::chrono::milliseconds(300));
    SetEvent(barreira);

    for (auto &t : th) t.join();
    return 0;
}
