module cache_tile_tb;
  logic clk=0, rst_n=0, rv0=0,rv1=0,wv=0; logic [1:0] way=0; logic [25:0] a0=0,a1=0,wa=0; logic [63:0] wd=0,d0,d1; logic h0,h1; logic [1:0] be=2'b11;
  always #5 clk=~clk;
  cache_tile_4way_2r dut(clk,rst_n,rv0,a0,h0,d0,rv1,a1,h1,d1,wv,wa,wd,be,way);
  initial begin
    #12; rst_n=1; #1; wv=1; wa=26'h123; wd=64'hdead_beef_cafe_f00d; #19; wv=0; #3; rv0=1; a0=26'h123; rv1=1; a1=26'h123; #3;
    $display("h0=%b d0=%h h1=%b d1=%h set=%0d rset=%0d rtag=%h v=%b tag=%h data=%h",h0,d0,h1,d1,a0[5:0],dut.r0_set,dut.r0_tag,dut.valid[0][35],dut.tags[0][35],dut.data[0][35]);
    if (!h0 || d0!==64'hdead_beef_cafe_f00d || !h1 || d1!==d0) $fatal(1,"dual read failed");
    $display("PASS: dual read hit/data"); $finish;
  end
endmodule
