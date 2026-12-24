`timescale 1ns/1ps
module ecoin_bridge;
reg clk=0, rst=1, uart_rx=1;
wire uart_tx;
ecoin_miner_top dut(.clk(clk),.rst(rst),.uart_rx(uart_rx),.uart_tx(uart_tx));
always #50 clk=~clk;
localparam BIT=8700;
localparam SLOT=25000000;
integer fd, out, rc, b, i, n, seq, last_seq=0, ack;
reg [7:0] received;
time started;
initial begin
  out=$fopen("response.txt","w");
  if (!out) $fatal(1,"Cannot open response.txt");
  #2000; rst=0;
  #1000;
  forever begin
    started=$time;
    #1;
    fd=$fopen("request.txt","r");
    if(fd) begin
      rc=$fscanf(fd,"%d",seq);
      if(rc!=1 || seq!=last_seq+1) $fatal(1,"Invalid request sequence");
      rc=$fscanf(fd,"%h",b);
      while(rc==1) begin
        if(b<0 || b>255) $fatal(1,"Invalid UART byte");
        uart_rx=0; #(BIT);
        for(i=0;i<8;i=i+1) begin uart_rx=b[i]; #(BIT); end
        uart_rx=1; #(BIT);
        rc=$fscanf(fd,"%h",b);
      end
      $fclose(fd);
      last_seq=seq;
      ack=$fopen("ack.txt","w");
      if(!ack) $fatal(1,"Cannot open ack.txt");
      $fdisplay(ack,"%0d",seq);
      $fclose(ack);
    end
    if($time-started>=SLOT) $fatal(1,"Request exceeds slot");
    #(SLOT-($time-started));
  end
end
initial forever begin
  @(negedge uart_tx); #(BIT+BIT/2);
  for(n=0;n<8;n=n+1) begin received[n]=uart_tx; #(BIT); end
  if(uart_tx===1'b1) begin $fdisplay(out,"%02x",received); $fflush(out); end
end
endmodule
