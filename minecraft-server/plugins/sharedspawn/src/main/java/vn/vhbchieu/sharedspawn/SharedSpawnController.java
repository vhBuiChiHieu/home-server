package vn.vhbchieu.sharedspawn;

import java.io.IOException;
import java.util.*;
import java.util.function.Function;
import java.util.logging.Logger;
import org.bukkit.*;
import org.bukkit.command.*;
import org.bukkit.entity.Player;
import org.bukkit.event.*;
import org.bukkit.event.player.PlayerRespawnEvent;
import org.bukkit.event.player.PlayerRespawnEvent.RespawnReason;
import org.bukkit.block.Block;
import vn.vhbchieu.sharedspawn.StateStore.Point;
import vn.vhbchieu.sharedspawn.StateStore.State;

public final class SharedSpawnController implements Listener, CommandExecutor, TabCompleter {
    private final StateStore store;
    private final Function<UUID, World> worlds;
    private final Logger logger;
    private State state;
    private long lastWarning;

    public SharedSpawnController(StateStore store, State state, Function<UUID, World> worlds, Logger logger) {
        this.store = store; this.state = state; this.worlds = worlds; this.logger = logger;
    }

    // Deliberately do not consult isOp() or permission nodes. Command blocks are denied too.
    private boolean authorized(CommandSender sender) {
        return sender instanceof ConsoleCommandSender
                || sender instanceof Player player && state.managers().contains(player.getUniqueId());
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!authorized(sender)) {
            sender.sendMessage("[SharedSpawn] Bạn không nằm trong danh sách được phép dùng lệnh này.");
            return true;
        }
        if (args.length != 1) return usage(sender);
        switch (args[0].toLowerCase(Locale.ROOT)) {
            case "status" -> {
                Point p = state.point();
                sender.sendMessage("[SharedSpawn] " + (state.enabled() ? "BẬT" : "TẮT")
                        + (p == null ? " | Chưa đặt điểm. Dùng /sharedspawn set rồi /sharedspawn on."
                        : " | " + p.worldName() + " " + p.x() + " " + p.y() + " " + p.z()));
            }
            case "set" -> {
                if (!(sender instanceof Player player)) {
                    sender.sendMessage("[SharedSpawn] Hãy đứng tại điểm đích và dùng lệnh trong game.");
                    return true;
                }
                Location at = player.getLocation();
                Location target = new Location(at.getWorld(), at.getBlockX() + 0.5, at.getBlockY(),
                        at.getBlockZ() + 0.5, at.getYaw(), at.getPitch());
                if (!safe(target)) {
                    sender.sendMessage("[SharedSpawn] Điểm chưa an toàn. Đứng trên một khối đầy, hai ô phía trên trống.");
                    return true;
                }
                Point point = new Point(target.getWorld().getUID(), target.getWorld().getName(),
                        target.getX(), target.getY(), target.getZ(), target.getYaw(), target.getPitch());
                if (persist(sender, new State(state.managers(), state.enabled(), point))) {
                    sender.sendMessage("[SharedSpawn] Đã lưu điểm. Chế độ đang " + (state.enabled() ? "BẬT." : "TẮT. Dùng /sharedspawn on để bật."));
                }
            }
            case "on" -> {
                if (state.point() == null) {
                    sender.sendMessage("[SharedSpawn] Chưa có điểm. Dùng /sharedspawn set trước.");
                    return true;
                }
                Location target = destination();
                if (target == null || !safe(target)) {
                    sender.sendMessage("[SharedSpawn] World không sẵn sàng hoặc điểm không an toàn; chưa bật.");
                    return true;
                }
                if (persist(sender, new State(state.managers(), true, state.point()))) {
                    sender.sendMessage("[SharedSpawn] Đã BẬT. Mọi người sẽ về điểm chung sau khi chết.");
                }
            }
            case "off" -> {
                if (persist(sender, new State(state.managers(), false, state.point()))) {
                    sender.sendMessage("[SharedSpawn] Đã TẮT. Hồi sinh theo giường/neo hoặc spawn mặc định.");
                }
            }
            default -> { return usage(sender); }
        }
        return true;
    }

    private boolean usage(CommandSender sender) {
        sender.sendMessage("/sharedspawn <set|on|off|status>");
        return true;
    }

    private boolean persist(CommandSender sender, State next) {
        try {
            store.save(next); // Publish in memory only after the durable file replacement succeeds.
            state = next;
            logger.info("State saved by " + sender.getName() + ": enabled=" + state.enabled() + ", point=" + state.point());
            return true;
        } catch (IOException error) {
            logger.log(java.util.logging.Level.SEVERE, "Could not save shared spawn; state unchanged", error);
            sender.sendMessage("[SharedSpawn] Không lưu được cấu hình; trạng thái chưa thay đổi.");
            return false;
        }
    }

    private Location destination() {
        Point p = state.point();
        if (p == null) return null;
        World world = worlds.apply(p.worldId());
        return world == null ? null : new Location(world, p.x(), p.y(), p.z(), p.yaw(), p.pitch());
    }

    /** Conservative check: full floor, two empty blocks, inside height and world border. */
    private boolean safe(Location target) {
        World world = target.getWorld();
        if (world == null || target.getY() <= world.getMinHeight()
                || target.getY() + 1 >= world.getMaxHeight() || !world.getWorldBorder().isInside(target)) return false;
        // Never generate new terrain because of a damaged or hand-edited configuration.
        if (!world.isChunkGenerated(target.getBlockX() >> 4, target.getBlockZ() >> 4)) return false;
        Block floor = world.getBlockAt(target.getBlockX(), target.getBlockY() - 1, target.getBlockZ());
        String type = floor.getType().name();
        if (Set.of("MAGMA_BLOCK", "CACTUS", "CAMPFIRE", "SOUL_CAMPFIRE", "POWDER_SNOW").contains(type)) return false;
        var box = floor.getBoundingBox();
        return floor.isSolid() && box.getMinX() <= target.getX() - 0.3
                && box.getMaxX() >= target.getX() + 0.3
                && box.getMinZ() <= target.getZ() - 0.3 && box.getMaxZ() >= target.getZ() + 0.3
                && Math.abs(box.getMaxY() - target.getY()) < 0.001
                && world.getBlockAt(target.getBlockX(), target.getBlockY(), target.getBlockZ()).isEmpty()
                && world.getBlockAt(target.getBlockX(), target.getBlockY() + 1, target.getBlockZ()).isEmpty();
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onRespawn(PlayerRespawnEvent event) {
        if (!state.enabled() || event.getRespawnReason() != RespawnReason.DEATH) return;
        Location target = destination();
        if (target != null && safe(target)) {
            // Changes this event only; never writes Player's personal bed/anchor spawn.
            event.setRespawnLocation(target);
        } else if (System.nanoTime() - lastWarning > 60_000_000_000L || lastWarning == 0) {
            lastWarning = System.nanoTime();
            logger.warning("Shared spawn unavailable or obstructed; keeping normal respawn. Repair point or /sharedspawn off.");
        }
    }

    @Override
    public List<String> onTabComplete(CommandSender sender, Command command, String alias, String[] args) {
        if (!authorized(sender) || args.length != 1) return List.of();
        String prefix = args[0].toLowerCase(Locale.ROOT);
        return List.of("set", "on", "off", "status").stream().filter(s -> s.startsWith(prefix)).toList();
    }
}
