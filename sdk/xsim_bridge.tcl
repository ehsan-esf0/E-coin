# Align virtual time with the HDL mailbox loop before accepting requests.
run 3000 ns
set ready [open ready.txt w]; close $ready
while {1} {
    if {[file exists stop.txt]} { break }
    if {![file exists request.txt]} { after 10; continue }
    set f [open request.txt r]; set seq [lindex [read $f] 0]; close $f
    file delete -force ack.txt
    if {[catch {run 25 ms} message]} { error $message }
    if {![file exists ack.txt]} { error "HDL did not acknowledge request $seq" }
    set f [open ack.txt r]; set ack [string trim [read $f]]; close $f
    if {$ack ne $seq} { error "Wrong HDL acknowledgement: $ack expected $seq" }
    file delete -force request.txt
    set done [open done.tmp w]; puts $done $seq; close $done
    file rename -force done.tmp done.txt
}
quit
