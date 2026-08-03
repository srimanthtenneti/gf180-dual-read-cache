module cache_local_row_decoder (
    input  logic       tile_en,
    input  logic [5:0] row_addr,
    output logic [63:0] row_onehot
);
    logic [3:0] pre0_n, pre1_n, pre2_n;

    // Active-low 2-to-4 predecode signals model the intended NAND2 cells.
    always_comb begin
        for (int k = 0; k < 4; k++) begin
            pre0_n[k] = ~(row_addr[1:0] == k[1:0]);
            pre1_n[k] = ~(row_addr[3:2] == k[1:0]);
            pre2_n[k] = ~(row_addr[5:4] == k[1:0]);
        end

        row_onehot = '0;
        for (int r = 0; r < 64; r++) begin
            // Physical implementation: NOR4(pre0_n, pre1_n, pre2_n,
            // tile_disable), followed by a tapered RWL buffer.
            row_onehot[r] = tile_en &
                            ~pre0_n[r[1:0]] &
                            ~pre1_n[r[3:2]] &
                            ~pre2_n[r[5:4]];
        end
    end
endmodule

