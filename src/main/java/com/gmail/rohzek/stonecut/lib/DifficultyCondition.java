package com.gmail.rohzek.stonecut.lib;

import com.mojang.serialization.Codec;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;

import net.neoforged.neoforge.common.conditions.ICondition;

/**
 * Loads a recipe only when the configured difficulty matches.
 * Changing the difficulty takes effect on /reload or world restart.
 */
public record DifficultyCondition(String difficulty) implements ICondition {
    public static final MapCodec<DifficultyCondition> CODEC = RecordCodecBuilder.mapCodec(instance -> instance.group(
            Codec.STRING.fieldOf("difficulty").forGetter(DifficultyCondition::difficulty)
    ).apply(instance, DifficultyCondition::new));

    @Override
    public boolean test(IContext context) {
        return ConfigurationManager.GENERAL.difficulty.get().equalsIgnoreCase(difficulty);
    }

    @Override
    public MapCodec<? extends ICondition> codec() {
        return CODEC;
    }
}
