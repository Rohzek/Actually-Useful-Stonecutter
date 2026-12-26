package com.gmail.rohzek.stonecut;

import org.apache.logging.log4j.LogManager;
import org.apache.logging.log4j.Logger;

import com.gmail.rohzek.stonecut.lib.ConfigurationManager;
import com.gmail.rohzek.stonecut.lib.DeferredRegistration;
import com.gmail.rohzek.stonecut.lib.Reference;

import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.ModContainer;
import net.neoforged.fml.common.Mod;
import net.neoforged.fml.config.ModConfig;
import net.neoforged.neoforge.common.NeoForge;
import net.neoforged.neoforge.event.server.ServerStartedEvent;

@Mod(Reference.MODID)
public class ActuallyUsefulStonecutter {
    public static final Logger LOGGER = LogManager.getLogger();

    public ActuallyUsefulStonecutter(IEventBus modEventBus, ModContainer modContainer) {
        DeferredRegistration.register(modEventBus);
        NeoForge.EVENT_BUS.addListener(ActuallyUsefulStonecutter::logRecipeCount);
        //? if >=26.3 {
        /*// 26.3 replaced COMMON; keep the old file name so existing settings carry over
        modContainer.registerConfig(ModConfig.Type.LOCAL, ConfigurationManager.SPEC, Reference.MODID + "-common.toml");
        *///?} else {
        modContainer.registerConfig(ModConfig.Type.COMMON, ConfigurationManager.SPEC);
        //?}
    }

    private static void logRecipeCount(ServerStartedEvent event) {
        long count = event.getServer().getRecipeManager().getRecipes().stream()
                .filter(recipe -> recipe.id().toString().contains(Reference.MODID + ":"))
                .count();
        LOGGER.info("Loaded {} stonecutter recipes for difficulty '{}'", count, ConfigurationManager.GENERAL.difficulty.get());
    }
}
