package vn.vhbchieu.sharedspawn;

import org.bukkit.plugin.java.JavaPlugin;

public final class SharedSpawnPlugin extends JavaPlugin {
    @Override
    public void onEnable() {
        try {
            saveDefaultConfig();
            var store = new StateStore(getDataFolder().toPath().resolve("config.yml"));
            var state = store.load();
            var controller = new SharedSpawnController(store, state, getServer()::getWorld, getLogger());
            var command = java.util.Objects.requireNonNull(getCommand("sharedspawn"));
            command.setExecutor(controller);
            command.setTabCompleter(controller);
            getServer().getPluginManager().registerEvents(controller, this);
            getLogger().info("Ready: enabled=" + state.enabled() + ", managers=" + state.managers().size()
                    + ", point=" + (state.point() == null ? "unset" : state.point()));
        } catch (Exception error) {
            getLogger().log(java.util.logging.Level.SEVERE, "SharedSpawn configuration invalid; disabling plugin", error);
            getServer().getPluginManager().disablePlugin(this);
        }
    }
}
