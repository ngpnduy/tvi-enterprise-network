#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/kvm.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <unistd.h>

static void fail(const char *name) { perror(name); exit(1); }
static void expired(int signal_number) { (void)signal_number; _exit(124); }

int main(void) {
    signal(SIGALRM, expired);
    alarm(5);
    int kvm = open("/dev/kvm", O_RDWR | O_CLOEXEC);
    if (kvm < 0) fail("open /dev/kvm");
    int api = ioctl(kvm, KVM_GET_API_VERSION, 0);
    if (api != 12) { fprintf(stderr, "Unexpected KVM API %d\n", api); return 1; }
    int vm = ioctl(kvm, KVM_CREATE_VM, 0);
    if (vm < 0) fail("KVM_CREATE_VM");
    if (ioctl(vm, KVM_SET_TSS_ADDR, 0xfffbd000UL) < 0) fail("KVM_SET_TSS_ADDR");
    unsigned char *memory = mmap(NULL, 4096, PROT_READ | PROT_WRITE,
                                MAP_SHARED | MAP_ANONYMOUS, -1, 0);
    if (memory == MAP_FAILED) fail("mmap guest memory");
    /* mov al,42; out 0x10,al; hlt. No disks, network or host port I/O. */
    const unsigned char code[] = {0xb0, 0x2a, 0xe6, 0x10, 0xf4};
    memcpy(memory, code, sizeof(code));
    struct kvm_userspace_memory_region region = {
        .slot = 0, .guest_phys_addr = 0x1000, .memory_size = 4096,
        .userspace_addr = (uint64_t)(uintptr_t)memory
    };
    if (ioctl(vm, KVM_SET_USER_MEMORY_REGION, &region) < 0) fail("KVM_SET_USER_MEMORY_REGION");
    int vcpu = ioctl(vm, KVM_CREATE_VCPU, 0);
    if (vcpu < 0) fail("KVM_CREATE_VCPU");
    struct kvm_sregs sregs;
    if (ioctl(vcpu, KVM_GET_SREGS, &sregs) < 0) fail("KVM_GET_SREGS");
    sregs.cs.base = 0;
    sregs.cs.selector = 0;
    if (ioctl(vcpu, KVM_SET_SREGS, &sregs) < 0) fail("KVM_SET_SREGS");
    struct kvm_regs regs = {.rip = 0x1000, .rflags = 2};
    if (ioctl(vcpu, KVM_SET_REGS, &regs) < 0) fail("KVM_SET_REGS");
    int run_size = ioctl(kvm, KVM_GET_VCPU_MMAP_SIZE, 0);
    if (run_size < (int)sizeof(struct kvm_run)) fail("KVM_GET_VCPU_MMAP_SIZE");
    struct kvm_run *run = mmap(NULL, run_size, PROT_READ | PROT_WRITE, MAP_SHARED, vcpu, 0);
    if (run == MAP_FAILED) fail("mmap kvm_run");
    if (ioctl(vcpu, KVM_RUN, 0) < 0) fail("KVM_RUN IO");
    if (run->exit_reason != KVM_EXIT_IO || run->io.direction != KVM_EXIT_IO_OUT ||
        run->io.port != 0x10 || run->io.size != 1 || run->io.count != 1 ||
        run->io.data_offset >= (uint64_t)run_size ||
        *((unsigned char *)run + run->io.data_offset) != 42) {
        fprintf(stderr, "Unexpected first VM exit %u\n", run->exit_reason);
        return 1;
    }
    if (ioctl(vcpu, KVM_RUN, 0) < 0) fail("KVM_RUN HLT");
    if (run->exit_reason != KVM_EXIT_HLT) {
        fprintf(stderr, "Unexpected final VM exit %u\n", run->exit_reason);
        return 1;
    }
    alarm(0);
    puts("{\"kvm_api_version\":12,\"create_vm\":\"PASS\",\"create_vcpu\":\"PASS\",\"guest_instructions_executed\":true,\"io_exit_value\":42,\"halt_exit\":true,\"result\":\"PASS\"}");
    munmap(run, run_size);
    munmap(memory, 4096);
    close(vcpu); close(vm); close(kvm);
    return 0;
}
