// Exercise the C ABI of the packaged ARM library under qemu-arm.
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
extern char *oppc_snapshot_v1(void);
extern void oppc_free_v1(char *);
int main(void) {
    for (int i=0;i<3;i++) {
        char *buf=oppc_snapshot_v1();
        if (!buf || !*buf) return 1;
        int found=0;
        for(char *row=strtok(buf,"\n");row;row=strtok(NULL,"\n")) {
            int pid;
            if(sscanf(row,"%d",&pid)==1 && pid==getpid()) found=1;
        }
        oppc_free_v1(buf);
        if (!found) return 2;
    }
    puts("armhf process enumeration and release OK");
    return 0;
}
