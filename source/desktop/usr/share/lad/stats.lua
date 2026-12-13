local function stats()
    local f = io.open(os.getenv("HOME").."/.config/lad/mpv-stats","w")
    if f then
        for _, name in ipairs({"hwdec-current","estimated-vf-fps","frame-drop-count","decoder-frame-drop-count"}) do
            f:write(name," = ",mp.get_property(name,"?"),"\n")
        end
        f:close()
    end
end
mp.add_hook("on_unload", 50, stats)
