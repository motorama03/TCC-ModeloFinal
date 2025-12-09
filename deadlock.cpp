#include <windows.h>
#include <thread>
#include <chrono>

HANDLE recurso1;
HANDLE recurso2;
HANDLE recurso3;
HANDLE recurso4;
HANDLE barreira;

void thread1() {
    WaitForSingleObject(recurso1, INFINITE);
    WaitForSingleObject(barreira, INFINITE);
    WaitForSingleObject(recurso2, INFINITE);

    ReleaseMutex(recurso2);
    ReleaseMutex(recurso1);
}

void thread2() {
    WaitForSingleObject(recurso2, INFINITE);
    WaitForSingleObject(barreira, INFINITE);
    WaitForSingleObject(recurso3, INFINITE);

    ReleaseMutex(recurso3);
    ReleaseMutex(recurso2);
}

void thread3() {
    WaitForSingleObject(recurso3, INFINITE);
    WaitForSingleObject(barreira, INFINITE);
    WaitForSingleObject(recurso4, INFINITE);

    ReleaseMutex(recurso4);
    ReleaseMutex(recurso3);
}

void thread4() {
    WaitForSingleObject(recurso4, INFINITE);
    WaitForSingleObject(barreira, INFINITE);
    WaitForSingleObject(recurso1, INFINITE);

    ReleaseMutex(recurso1);
    ReleaseMutex(recurso4);
}

int main() {
    recurso1 = CreateMutex(NULL, FALSE, NULL);
    recurso2 = CreateMutex(NULL, FALSE, NULL);
    recurso3 = CreateMutex(NULL, FALSE, NULL);
    recurso4 = CreateMutex(NULL, FALSE, NULL);

    barreira = CreateEvent(NULL, TRUE, FALSE, NULL);

    std::thread t1(thread1);
    std::thread t2(thread2);
    std::thread t3(thread3);
    std::thread t4(thread4);

    std::this_thread::sleep_for(std::chrono::milliseconds(200));

    // Libera todas as threads ao mesmo tempo
    SetEvent(barreira);

    t1.join();
    t2.join();
    t3.join();
    t4.join();

    return 0;
}
