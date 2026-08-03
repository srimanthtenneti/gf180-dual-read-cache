module cache_way_mux_2r (
    input  logic [3:0]  r0_way_hit,
    input  logic [255:0] r0_way_data,
    output logic        r0_hit,
    output logic        r0_multi_hit,
    output logic [63:0] r0_data,
    input  logic [3:0]  r1_way_hit,
    input  logic [255:0] r1_way_data,
    output logic        r1_hit,
    output logic        r1_multi_hit,
    output logic [63:0] r1_data
);
    always_comb begin
        r0_hit = |r0_way_hit;
        r1_hit = |r1_way_hit;
        r0_multi_hit = (r0_way_hit != 4'b0000) &&
                       ((r0_way_hit & (r0_way_hit - 4'b0001)) != 4'b0000);
        r1_multi_hit = (r1_way_hit != 4'b0000) &&
                       ((r1_way_hit & (r1_way_hit - 4'b0001)) != 4'b0000);
        r0_data = '0;
        r1_data = '0;
        for (int w = 0; w < 4; w++) begin
            r0_data |= r0_way_data[w*64 +: 64] & {64{r0_way_hit[w]}};
            r1_data |= r1_way_data[w*64 +: 64] & {64{r1_way_hit[w]}};
        end
    end
endmodule
