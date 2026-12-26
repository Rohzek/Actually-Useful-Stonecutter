package com.gmail.rohzek.stonecut.lib;

import com.mojang.serialization.MapCodec;

import net.neoforged.bus.api.IEventBus;
import net.neoforged.neoforge.common.conditions.ICondition;
import net.neoforged.neoforge.registries.DeferredRegister;
import net.neoforged.neoforge.registries.NeoForgeRegistries;

public class DeferredRegistration {
    public static final DeferredRegister<MapCodec<? extends ICondition>> CONDITIONS =
            DeferredRegister.create(NeoForgeRegistries.Keys.CONDITION_CODECS, Reference.MODID);

    static {
        CONDITIONS.register("difficulty", () -> DifficultyCondition.CODEC);
    }

    public static void register(IEventBus bus) {
        CONDITIONS.register(bus);
    }
}
