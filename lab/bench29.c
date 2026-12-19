/* Use wait4 from a small parent to avoid measuring the Python test harness. */
#include <sys/wait.h>
#include <sys/resource.h>
#include <unistd.h>
#include <stdio.h>
int main(int argc,char**argv){
    if(argc<2)return 1;
    pid_t pid=fork();
    if(pid<0)return 1;
    if(!pid){execvp(argv[1],argv+1);_exit(127);}
    int status;
    struct rusage usage;
    if(wait4(pid,&status,0,&usage)<0 || !WIFEXITED(status))return 1;
    printf("%s peak RSS %ld KiB\n",argv[1],usage.ru_maxrss);
    return WEXITSTATUS(status);
}
