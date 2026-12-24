# Each request advances exactly one virtual-time slot. No wall-clock mining.
set ready [open ready.txt w]; close $ready
while {1} {
    if {[file exists stop.txt]} { break }
    if {![file exists request.txt]} { after 10; continue }
    if {[catch {run 25 ms} message]} { puts stderr $message; exit 1 }
    file delete -force request.txt
    set done [open done.tmp w]; close $done
    file rename -force done.tmp done.txt
}
quit
