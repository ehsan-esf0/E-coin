// Testbench only: no mining logic. 10 MHz virtual clock, 87 clocks/bit.
`timescale 1ns/1ps
module ecoin_bridge;
reg clk=0, rst=1, uart_rx=1;
wire uart_tx;
ecoin_miner_top dut(.clk(clk),.rst(rst),.uart_rx(uart_rx),.uart_tx(uart_tx));
always #50 clk=~clk;
localparam BIT=8700;
integer c, n, i, rc;
reg [7:0] received;
integer b;
reg [8*1024-1:0] line;
// Input reader runs independently of UART receiver. Poll stdin only at
// command boundaries; virtual time advances while processing a command.
initial begin
  repeat(10) @(negedge clk); rst=0;
  forever begin
    rc=$fscanf(32'h80000000,"%h",b);
    if(rc!=1) $finish;
    if(b==256) begin #(BIT*2000); c=$fgetc(32'h80000000); $display("READY"); $fflush(); end
    else begin
    uart_rx=0; #(BIT);
    for(i=0;i<8;i=i+1) begin uart_rx=b[i]; #(BIT); end
    uart_rx=1; #(BIT);
    c=$fgetc(32'h80000000);
    if(c==10) begin
      // Allow response and mining progress before reading next command.
      #(BIT*200);
    end
    end
  end
end
initial forever begin
  @(negedge uart_tx); #(BIT+BIT/2);
  for(n=0;n<8;n=n+1) begin received[n]=uart_tx; #(BIT); end
  if(uart_tx===1'b1) begin $display("RX %02x",received); $fflush(); end
end
endmodule
